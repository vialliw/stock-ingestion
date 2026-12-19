"""Backend data/indicator engine for the Lightweight Charts Deep Dive tab.

LC-T1 contract (devin_blackboard/TASKS.json):

* Data source is ``daily_close``.  ``Date``/``Ticker``/``Open``/``High``/
  ``Low``/``Close``/``Volume`` are the *adjusted* OHLCV contract —
  ``RawClose`` is never used for chart prices.
* ``build_ohlcv_sql`` emits injection-safe SQL by construction: the
  symbol is embedded only after strict token validation, the timeframe
  branches on a whitelist (never interpolated), and dates are emitted
  only as strictly-validated ISO ``YYYY-MM-DD`` literals.
* Weekly bars use the project nominal-Friday key
  ``(date_trunc('week', Date)::DATE + 4)`` (same convention as
  ``DatabaseManager.rebuild_weekly_close``); monthly bars use the
  calendar month-end (``last_day(Date)``).
* All indicators are vectorized pandas/numpy — no explicit loops:

  * WMA fast/slow on ``Close`` — linear weights ``1..n`` via a single
    vectorized rolling dot-product.
  * PPO — standard EMA-based: ``ema_fast``/``ema_slow`` of ``Close``
    (``ewm(span=n, adjust=False)``), ``ppo = 100 * (fast - slow) / slow``,
    ``signal = EMA(ppo, ppo_signal)``, ``histogram = ppo - signal``.
  * Bollinger — ``central = SMA(window)``; ``upper/lower = central +/-
    bollinger_std * sd`` where ``sd`` is the **population** standard
    deviation (``ddof=0``), matching classic Bollinger-band practice.
  * ATR — True Range ``max(high-low, |high-prev_close|, |low-prev_close|)``
    (first bar's TR is ``high-low``) smoothed **Wilder-style** as an EMA
    with ``alpha = 1/atr_window`` (``ewm(adjust=False)``), the standard
    pandas equivalent of Wilder's recursive average.
  * Williams %R — ``-100 * (HH - Close) / (HH - LL)`` over
    ``willr_window``; Stochastic — **slow** stochastic per the
    stockcharts.com convention: raw ``%K = 100 * (Close - LL)/(HH - LL)``
    over ``stoch_k`` bars, slowed by a ``stoch_slowing``-bar SMA into the
    plotted ``stoch_k``, with ``%D`` its ``stoch_d``-bar SMA.  A flat
    window (``HH == LL``) is masked to NaN rather than dividing by zero.

* ``build_chart_payload`` returns JSON-serializable primitives for the
  vendored Lightweight Charts component (LC-T2): ``meta``,
  ``options`` (light theme), ``series`` (candles + indicator lines) and
  echoed ``toggles``.  NaN/non-finite points are dropped and times are
  ascending, unique ``YYYY-MM-DD`` business-day strings.
"""

from __future__ import annotations

import datetime as _dt
import re
from typing import Callable, List, Mapping, Optional

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Public constants (LC-T1 contract).
# ---------------------------------------------------------------------------

TIMEFRAMES = ("daily", "weekly", "monthly")

DEFAULT_LOOKBACK_YEARS = 3
DEFAULT_WMA_FAST = 4
DEFAULT_WMA_SLOW = 14
DEFAULT_PPO_FAST = 12
DEFAULT_PPO_SLOW = 26
DEFAULT_PPO_SIGNAL = 9
DEFAULT_BOLLINGER_WINDOW = 20
DEFAULT_BOLLINGER_STD = 2.0
DEFAULT_ATR_WINDOW = 14
DEFAULT_WILLR_WINDOW = 14
DEFAULT_STOCH_K = 14
DEFAULT_STOCH_SLOWING = 3
DEFAULT_STOCH_D = 3

# Adjusted-OHLCV column contract returned by every timeframe query.
OHLCV_COLUMNS = ["Date", "Ticker", "Open", "High", "Low", "Close", "Volume"]

# Toggle keys echoed verbatim by ``build_chart_payload``.
TOGGLE_KEYS = (
    "wma_fast",
    "wma_slow",
    "ppo",
    "bollinger",
    "atr",
    "volume_profile",
    "willr",
    "stoch",
)

# Indicator DataFrame column -> payload series key.
_LINE_SERIES_COLUMNS = {
    "wma_fast": "wma_fast",
    "wma_slow": "wma_slow",
    "ppo": "ppo",
    "ppo_signal": "ppo_signal",
    "ppo_histogram": "ppo_histogram",
    "bollinger_upper": "bollinger_upper",
    "bollinger_central": "bollinger_central",
    "bollinger_lower": "bollinger_lower",
    "atr": "atr",
    "willr": "willr",
    "stoch_k": "stoch_k",
    "stoch_d": "stoch_d",
}

# Strict ticker-token grammar: letters, digits and the characters used by
# real-world symbols (BRK.B, RDS-A, ^GSPC, EURUSD=X).  Anything else —
# quotes, spaces, semicolons, parentheses — is rejected before the symbol
# can reach SQL, so injection is impossible by construction.
_SYMBOL_RE = re.compile(r"^[A-Z0-9._^=\-]{1,20}$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ---------------------------------------------------------------------------
# Validation helpers.
# ---------------------------------------------------------------------------


def _validate_symbol(symbol) -> str:
    """Return ``symbol`` upper-cased/stripped after strict token checks."""
    text = str(symbol).strip().upper()
    if not _SYMBOL_RE.fullmatch(text):
        raise ValueError(
            "symbol must be a ticker token of 1-20 characters matching "
            "[A-Z0-9._^=-]; got %r" % (symbol,)
        )
    return text


def _validate_timeframe(timeframe) -> str:
    """Return ``timeframe`` lower-cased/stripped if whitelisted."""
    text = str(timeframe).strip().lower()
    if text not in TIMEFRAMES:
        raise ValueError(
            "timeframe must be one of %s; got %r" % (TIMEFRAMES, timeframe)
        )
    return text


def _coerce_iso_date(value, name: str) -> str:
    """Return a validated ``YYYY-MM-DD`` string for ``value``.

    Accepts ``datetime.date``/``datetime``/``pandas.Timestamp`` (converted
    to their calendar date) or an ISO ``YYYY-MM-DD`` string that parses
    as a real calendar date.  Anything else is a ``ValueError`` — the
    returned string is safe to embed verbatim as a SQL ``DATE`` literal.
    """
    if isinstance(value, _dt.datetime):
        # covers pd.Timestamp (datetime subclass) too
        return value.date().isoformat()
    if isinstance(value, _dt.date):
        return value.isoformat()
    text = str(value).strip()
    if not _ISO_DATE_RE.fullmatch(text):
        raise ValueError(
            "%s must be an ISO YYYY-MM-DD date; got %r" % (name, value)
        )
    try:
        parsed = _dt.date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(
            "%s is not a valid calendar date: %r" % (name, value)
        ) from exc
    return parsed.isoformat()


def _positive_int(value, name: str) -> int:
    """Validate ``value`` is a positive integer (bool rejected)."""
    if isinstance(value, bool):
        raise ValueError("%s must be a positive integer; got %r" % (name, value))
    if isinstance(value, (int, np.integer)):
        ivalue = int(value)
    elif isinstance(value, (float, np.floating)) and float(value).is_integer():
        ivalue = int(value)
    else:
        raise ValueError("%s must be a positive integer; got %r" % (name, value))
    if ivalue < 1:
        raise ValueError("%s must be a positive integer; got %r" % (name, value))
    return ivalue


def _positive_float(value, name: str) -> float:
    """Validate ``value`` is a positive real number (bool rejected)."""
    if isinstance(value, bool) or not isinstance(
        value, (int, float, np.integer, np.floating)
    ):
        raise ValueError(
            "%s must be a positive number; got %r" % (name, value)
        )
    fvalue = float(value)
    if not np.isfinite(fvalue) or fvalue <= 0.0:
        raise ValueError(
            "%s must be a positive number; got %r" % (name, value)
        )
    return fvalue


# ---------------------------------------------------------------------------
# SQL adapter.
# ---------------------------------------------------------------------------


def build_ohlcv_sql(symbol, timeframe, start_date, end_date) -> str:
    """Build the injection-safe OHLCV query for one symbol/timeframe.

    ``daily`` selects ``daily_close`` rows ordered by ``Date`` ascending.
    ``weekly`` aggregates to the project nominal-Friday key
    ``(date_trunc('week', Date)::DATE + 4)`` and ``monthly`` to the
    calendar month-end ``last_day(Date)``; both use
    ``arg_min(Open, Date)`` for the period's first Open,
    ``arg_max(Close, Date)`` for the last Close, ``max(High)``,
    ``min(Low)`` and ``sum(Volume)`` — identical semantics to
    ``DatabaseManager.rebuild_weekly_close``.  Filtering on the raw daily
    ``Date`` means a partial first/last period is returned as-is.
    """
    sym = _validate_symbol(symbol)
    tf = _validate_timeframe(timeframe)
    start = _coerce_iso_date(start_date, "start_date")
    end = _coerce_iso_date(end_date, "end_date")
    if start > end:
        raise ValueError(
            "start_date must be on or before end_date; got %s > %s"
            % (start, end)
        )

    where = (
        "WHERE Ticker = '%s' AND Date >= DATE '%s' AND Date <= DATE '%s'"
        % (sym, start, end)
    )

    if tf == "daily":
        return (
            "SELECT Date, Ticker, Open, High, Low, Close, Volume\n"
            "FROM daily_close\n"
            "%s\n"
            "ORDER BY Date ASC" % where
        )

    if tf == "weekly":
        # Project convention (src/db.py rebuild_weekly_close): the ISO
        # Monday from date_trunc plus 4 days is the *nominal* Friday —
        # the week key is the Friday even for holiday-shortened or
        # still-partial weeks.
        period_key = "(date_trunc('week', Date)::DATE + 4)"
    else:  # monthly — calendar month-end date
        period_key = "last_day(Date)"

    return (
        "SELECT\n"
        "    %(key)s AS Date,\n"
        "    Ticker,\n"
        "    arg_min(Open, Date) AS Open,\n"
        "    max(High) AS High,\n"
        "    min(Low) AS Low,\n"
        "    arg_max(Close, Date) AS Close,\n"
        "    sum(Volume) AS Volume\n"
        "FROM daily_close\n"
        "%(where)s\n"
        "GROUP BY 1, 2\n"
        "ORDER BY Date ASC" % {"key": period_key, "where": where}
    )


def load_ohlcv(
    symbol,
    timeframe,
    start_date,
    end_date,
    fetch_fn: Callable[[str], Optional[pd.DataFrame]],
) -> pd.DataFrame:
    """Load OHLCV bars through ``fetch_fn`` and normalize the frame.

    ``fetch_fn`` is any ``sql -> DataFrame | None`` callable — e.g. the
    Streamlit app's ``cached_fetch_dataframe`` partial.  A ``None`` or
    empty result returns an empty frame with the OHLCV column contract
    so the caller can render an info message instead of handling
    exceptions.  Otherwise the frame is trimmed to the OHLCV columns,
    ``Date`` is coerced to timestamps, and rows are deduplicated on
    ``Date`` (last wins) and sorted ascending.
    """
    if not callable(fetch_fn):
        raise ValueError("fetch_fn must be a callable sql -> DataFrame")
    sql = build_ohlcv_sql(symbol, timeframe, start_date, end_date)
    frame = fetch_fn(sql)
    if frame is None or len(frame) == 0:
        return pd.DataFrame(columns=OHLCV_COLUMNS)

    missing = [c for c in OHLCV_COLUMNS if c not in frame.columns]
    if missing:
        raise ValueError(
            "fetch_fn result is missing OHLCV columns: %s" % missing
        )
    out = frame.loc[:, OHLCV_COLUMNS].copy()
    out["Date"] = pd.to_datetime(out["Date"])
    out = out.drop_duplicates(subset="Date", keep="last")
    out = out.sort_values("Date", kind="stable").reset_index(drop=True)
    return out


# ---------------------------------------------------------------------------
# Indicator engine (all vectorized).
# ---------------------------------------------------------------------------


def _wma(close: pd.Series, window: int) -> pd.Series:
    """Linearly-weighted moving average of ``close`` over ``window`` bars.

    Weight ``i`` (1..window) applies to the i-th-oldest observation in the
    window, so the newest bar has weight ``window``.  Implemented as a
    single vectorized rolling dot-product — no explicit loop.  Requires a
    full window (``min_periods=window``); earlier bars are NaN.
    """
    weights = np.arange(1, window + 1, dtype=float)
    denom = float(weights.sum())
    return close.rolling(window, min_periods=window).apply(
        lambda w: float(np.dot(w, weights) / denom), raw=True
    )


def add_indicators(
    df: pd.DataFrame,
    wma_fast: int = DEFAULT_WMA_FAST,
    wma_slow: int = DEFAULT_WMA_SLOW,
    ppo_fast: int = DEFAULT_PPO_FAST,
    ppo_slow: int = DEFAULT_PPO_SLOW,
    ppo_signal: int = DEFAULT_PPO_SIGNAL,
    bollinger_window: int = DEFAULT_BOLLINGER_WINDOW,
    bollinger_std: float = DEFAULT_BOLLINGER_STD,
    atr_window: int = DEFAULT_ATR_WINDOW,
    willr_window: int = DEFAULT_WILLR_WINDOW,
    stoch_k: int = DEFAULT_STOCH_K,
    stoch_slowing: int = DEFAULT_STOCH_SLOWING,
    stoch_d: int = DEFAULT_STOCH_D,
) -> pd.DataFrame:
    """Return a copy of ``df`` with all Deep-Dive indicator columns added.

    Columns added: ``wma_fast``, ``wma_slow``, ``ppo``, ``ppo_signal``,
    ``ppo_histogram``, ``bollinger_upper``, ``bollinger_central``,
    ``bollinger_lower``, ``atr``, ``willr``, ``stoch_k``, ``stoch_d``.

    All window parameters must be positive integers and ``bollinger_std``
    a positive number — they are user-defined, so ``fast`` is *not*
    required to be below ``slow``.  The input is sorted by ``Date``
    ascending on a copy first (indicators are order-dependent); the
    caller's frame is never mutated.
    """
    wma_fast = _positive_int(wma_fast, "wma_fast")
    wma_slow = _positive_int(wma_slow, "wma_slow")
    ppo_fast = _positive_int(ppo_fast, "ppo_fast")
    ppo_slow = _positive_int(ppo_slow, "ppo_slow")
    ppo_signal = _positive_int(ppo_signal, "ppo_signal")
    bollinger_window = _positive_int(bollinger_window, "bollinger_window")
    bollinger_std = _positive_float(bollinger_std, "bollinger_std")
    atr_window = _positive_int(atr_window, "atr_window")
    willr_window = _positive_int(willr_window, "willr_window")
    stoch_k = _positive_int(stoch_k, "stoch_k")
    stoch_slowing = _positive_int(stoch_slowing, "stoch_slowing")
    stoch_d = _positive_int(stoch_d, "stoch_d")

    missing = [c for c in ("Date", "Open", "High", "Low", "Close") if c not in df.columns]
    if missing:
        raise ValueError("df is missing OHLC columns: %s" % missing)

    out = df.copy()
    out["Date"] = pd.to_datetime(out["Date"])
    out = out.sort_values("Date", kind="stable").reset_index(drop=True)

    close = pd.to_numeric(out["Close"], errors="coerce")
    high = pd.to_numeric(out["High"], errors="coerce")
    low = pd.to_numeric(out["Low"], errors="coerce")

    # WMA overlays (user-defined lengths; fast may legitimately exceed slow).
    out["wma_fast"] = _wma(close, wma_fast)
    out["wma_slow"] = _wma(close, wma_slow)

    # PPO — standard EMA construction.  ewm(adjust=False) is the
    # recursive EMA; min_periods=0 so values exist from the first bar.
    ema_fast = close.ewm(span=ppo_fast, adjust=False, min_periods=0).mean()
    ema_slow = close.ewm(span=ppo_slow, adjust=False, min_periods=0).mean()
    ppo = 100.0 * (ema_fast - ema_slow) / ema_slow.mask(ema_slow == 0.0)
    out["ppo"] = ppo
    out["ppo_signal"] = ppo.ewm(span=ppo_signal, adjust=False, min_periods=0).mean()
    out["ppo_histogram"] = ppo - out["ppo_signal"]

    # Bollinger — population standard deviation (ddof=0), the classic
    # Bollinger-band convention.
    central = close.rolling(bollinger_window, min_periods=bollinger_window).mean()
    sd = close.rolling(bollinger_window, min_periods=bollinger_window).std(ddof=0)
    out["bollinger_central"] = central
    out["bollinger_upper"] = central + bollinger_std * sd
    out["bollinger_lower"] = central - bollinger_std * sd

    # ATR — True Range then Wilder-style smoothing implemented as
    # ewm(alpha=1/atr_window, adjust=False).  The first bar's TR is
    # high-low (no previous close); DataFrame.max skips the NaN
    # previous-close terms on that bar.
    prev_close = close.shift(1)
    tr = pd.concat(
        [high - low, (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    out["atr"] = tr.ewm(
        alpha=1.0 / atr_window, adjust=False, min_periods=0
    ).mean()

    # Williams %R — -100 * (HH - Close) / (HH - LL) over willr_window.
    # A flat window (HH == LL) has no range: mask to NaN instead of
    # dividing by zero so the payload drops the point.
    hh_w = high.rolling(willr_window, min_periods=willr_window).max()
    ll_w = low.rolling(willr_window, min_periods=willr_window).min()
    willr_range = hh_w - ll_w
    out["willr"] = (
        -100.0 * (hh_w - close) / willr_range
    ).mask(willr_range == 0.0)

    # Slow Stochastic (stockcharts.com convention) — raw fast %K =
    # 100 * (Close - LL) / (HH - LL) over stoch_k bars with the same
    # zero-range guard.  The plotted stoch_k is the stoch_slowing-bar
    # SMA of fast %K (this smoothing is what makes %K non-congruent to
    # Williams %R); stoch_d is the stoch_d-bar SMA of the slowed %K.
    hh_s = high.rolling(stoch_k, min_periods=stoch_k).max()
    ll_s = low.rolling(stoch_k, min_periods=stoch_k).min()
    stoch_range = hh_s - ll_s
    fast_k = (100.0 * (close - ll_s) / stoch_range).mask(stoch_range == 0.0)
    k = fast_k.rolling(stoch_slowing, min_periods=stoch_slowing).mean()
    out["stoch_k"] = k
    out["stoch_d"] = k.rolling(stoch_d, min_periods=stoch_d).mean()

    return out


# ---------------------------------------------------------------------------
# Chart payload.
# ---------------------------------------------------------------------------


def _numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _finite_mask(series: pd.Series) -> pd.Series:
    return pd.Series(
        np.isfinite(series.to_numpy(dtype=float, na_value=np.nan)),
        index=series.index,
    )


def _line_points(times: pd.Series, values: pd.Series) -> List[dict]:
    """``{"time","value"}`` points for finite values only."""
    mask = _finite_mask(values)
    return [
        {"time": t, "value": float(v)}
        for t, v in zip(times[mask], values[mask])
    ]


def build_chart_payload(df, symbol, timeframe, toggles) -> dict:
    """Serialize ``df`` (OHLCV + optional indicator columns) to the
    Lightweight Charts payload contract.

    Returns a ``json.dumps``-safe dict of primitive types::

        {
          "meta": {"symbol", "timeframe", "price_basis": "adjusted",
                   "bar_count"},
          "options": {"theme": "light"},
          "series": {"candles": [...], "volume": [...],
                     "wma_fast": [...], "wma_slow": [...],
                     "ppo": [...], "ppo_signal": [...],
                     "ppo_histogram": [...],
                     "bollinger_upper": [...], "bollinger_central": [...],
                     "bollinger_lower": [...], "atr": [...],
                     "willr": [...], "stoch_k": [...], "stoch_d": [...]},
          "toggles": {"wma_fast": bool, "wma_slow": bool, "ppo": bool,
                      "bollinger": bool, "atr": bool,
                      "volume_profile": bool, "willr": bool,
                      "stoch": bool},
        }

    Candle points carry ``time``/``open``/``high``/``low``/``close``;
    line and volume points carry ``time``/``value``.  NaN/non-finite
    points are dropped; times are ascending unique ``YYYY-MM-DD``
    strings.  Missing indicator columns serialize as empty series so a
    bare OHLCV frame still produces a valid payload.
    """
    sym = _validate_symbol(symbol)
    tf = _validate_timeframe(timeframe)
    if not isinstance(toggles, Mapping):
        raise ValueError(
            "toggles must be a mapping of indicator enable flags; got %r"
            % (toggles,)
        )
    toggle_flags = {key: bool(toggles.get(key, False)) for key in TOGGLE_KEYS}

    if df is None or len(df) == 0:
        candles: List[dict] = []
        volume: List[dict] = []
        line_series = {key: [] for key in _LINE_SERIES_COLUMNS.values()}
    else:
        required = ("Date", "Open", "High", "Low", "Close", "Volume")
        missing = [c for c in required if c not in df.columns]
        if missing:
            raise ValueError("df is missing OHLCV columns: %s" % missing)

        frame = df.copy()
        frame["Date"] = pd.to_datetime(frame["Date"])
        frame = frame.drop_duplicates(subset="Date", keep="last")
        frame = frame.sort_values("Date", kind="stable").reset_index(drop=True)
        times = frame["Date"].dt.strftime("%Y-%m-%d")

        open_ = _numeric(frame["Open"])
        high = _numeric(frame["High"])
        low = _numeric(frame["Low"])
        close = _numeric(frame["Close"])
        candle_mask = (
            _finite_mask(open_)
            & _finite_mask(high)
            & _finite_mask(low)
            & _finite_mask(close)
        )
        candles = [
            {
                "time": t,
                "open": float(o),
                "high": float(h),
                "low": float(l),
                "close": float(c),
            }
            for t, o, h, l, c in zip(
                times[candle_mask],
                open_[candle_mask],
                high[candle_mask],
                low[candle_mask],
                close[candle_mask],
            )
        ]

        volume = _line_points(times, _numeric(frame["Volume"]))
        line_series = {
            key: _line_points(times, _numeric(frame[col]))
            if col in frame.columns
            else []
            for key, col in _LINE_SERIES_COLUMNS.items()
        }

    series = {"candles": candles, "volume": volume}
    series.update(line_series)

    return {
        "meta": {
            "symbol": sym,
            "timeframe": tf,
            "price_basis": "adjusted",
            "bar_count": len(candles),
        },
        "options": {"theme": "light"},
        "series": series,
        "toggles": toggle_flags,
    }
