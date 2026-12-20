"""Interactive Streamlit report app with ten tabs — the weekly
Volume Acceleration/Deceleration dashboard first, then the daily
granularity of the same report, then Predefined Scan, then the two
legacy daily reports, then Market Breadth, then Relative Rotation
(RRG), then Fear & Greed, then Correlation, then Deep Dive:

* **"Volume Acceleration/Deceleration"**: executive/trader dashboard
  over the combined weekly report from
  ``docs/report_idea/report_weekly_trends.md`` — all four non-Normal
  volume regimes among the top-K most-liquid names, ordered by regime
  priority (Strong Acceleration, Acceleration, Strong Deceleration,
  Deceleration) then ``rvol`` descending.  The source md is internally
  inconsistent — its SQL ranks Deceleration above Strong Deceleration
  while its own interpretation guide's recommended reading order puts
  Strong Deceleration third; the guide wins (PM-approved deviation).
  On top of the report: a KPI strip, collapsed-parameters expander,
  regime/search filters, a Strong-Acceleration callout, a sortable
  styled master table with a master-detail candlestick+volume card,
  and four Vega-Lite charts (EWC-T1; replaced the three legacy weekly
  tabs — "Weekly — Combined Regimes", "Weekly — Acceleration" and
  "Weekly — Deceleration" — after the EWC-T2 verification gate).
* **"Predefined Scan"**: curated Bollinger Band crossover scans over
  ``daily_close`` — a Bullish "Lower Band Crossover" (the query from
  ``scripts/query_stock_ingestion_bullish_crossover_bollinger.py``)
  and its Bearish "Upper Band Crossover" mirror, rendered as nested
  sub-tabs under a shared Weekly/Daily granularity radio, an
  as-of-date selectbox (``yyyy/mm/dd``, latest session = last
  Friday's data by default) and a ticker-search field.  Each scan
  shows a KPI strip, a signal grid whose last column is a per-row
  "→" button and a detail card with candle history; the button pushes
  the ticker into the Deep Dive ``dd_symbol`` widget and clicks the
  Deep Dive tab header client-side (Streamlit has no server-side tab
  switch).
* **"Daily — Top 25 by Dollar Volume"**: the top-N tickers ranked by
  latest (most recent trading day) dollar volume, enriched with the
  RVOL / regime edge metrics (latest dollar volume, relative volume,
  pct change, volume regime classification, share of total average
  dollar volume).  The query is the one inside
  ``docs/report_idea/report_Acceleration Candidates (RVOL significantly
  above norm).md`` — note the two daily md filenames are *swapped* vs
  their contents; tabs are labelled by intent, not filename.
* **"Daily — Acceleration Candidates"**: filters ``rvol >= threshold``
  among the top-K most-liquid names by latest dollar volume, ordered
  by ``rvol`` descending.  The query is the one inside
  ``docs/report_idea/report_Top 25 by Approximate Dollar Volume.md``.
* **"Market Breadth"**: the 5-panel market breadth dashboard ported
  from the legacy ``breadth_builder02.py`` (SQL, EMA seeding,
  indicator formulas, figure construction and interpretation guide
  live verbatim in ``scripts/breadth_dashboard.py``) — SPY
  candlestick + 50-day EMA, % above SMA50/SMA200, net advances &
  volume ratio, and new highs vs. new lows.  ``plotly`` is imported
  lazily inside the tab path so this module stays importable without
  it.  The trailing-years widget defaults to
  ``reports.market_breadth_years`` (0 = all data).
* **"Relative Rotation (RRG)"**: the animated Relative Rotation Graph
  dashboard ported from the legacy ``plot_rrg_chart_gemini10b.py``
  (RRG presets, weekly_close query, RS-Ratio/RS-Momentum math, spline
  trails and the LLM analysis-prompt JSON live verbatim in
  ``scripts/rrg_dashboard.py``, lazily imported — it in turn
  lazy-imports ``plotly``/``scipy``).  Reads the persisted
  ``weekly_close`` table.  A preset ``st.selectbox`` picks one of the
  seven configurations (six legacy + the ``Mag7`` project addition)
  or a ``Custom`` ad-hoc ticker list (free-text comma-separated
  symbols, regex-validated before they reach the query); period /
  trail / lookback-years / benchmark widgets default to the preset's
  values (period=14 / trail=3 / 3 years / SPY for Custom).
* **"Fear & Greed"**: the CNN Fear & Greed dashboard over the
  ``fear_greed_history`` table (F18-T1 — strict MVP of the user's
  dashboard proposal).  All SQL / window slicing / figure construction
  lives in ``scripts/fear_greed_dashboard.py`` (lazily imported — it in
  turn lazy-imports ``plotly``): a headline 0-100 gauge with the five
  rating bands and a delta vs the previous trading day, an
  ``fg_score`` history line over five semi-transparent rating-band
  zones (optional MA20/MA50 overlay plus an optional SPY close overlay
  on a secondary right-side axis, inner-joined onto the F&G trading
  days), and a rating heatmap covering
  the nine ``*_rating`` sub-indicator columns (ordinal-mapped cells,
  raw value + rating in the hover).  A window radio slices the frame
  post-query in pandas — ``1M/3M/6M/YTD/1Y/2Y/Max``, default ``1Y``;
  ``YTD`` anchors to Jan 1 of the latest year present *in the data*.
* **"Correlation"**: the multi-asset correlation dashboard from
  ``docs/enhancements/20260922a.md`` over the existing ``daily_close``
  table (F22-T1) — five series (^TNX 10Y yield, CL=F WTI crude, ^IRX
  13-week T-bill proxy, SPY, SMH) pivoted to a wide Date x label frame
  and inner-aligned via ``dropna`` (CL=F trades on equity holidays).
  All SQL / pandas shaping / figure construction lives in
  ``scripts/correlation_dashboard.py`` (lazily imported — it in turn
  lazy-imports ``plotly``): side-by-side levels vs returns correlation
  heatmaps, a base-100 normalized overlay, a three-row multi-panel
  overlay (WTI vs TNX / SPY+SMH vs TNX / IRX+TNX), rolling-window
  return correlations with a dashed y=0 line, and a scatter with OLS
  trendline + Pearson corr in the title.  A collapsed "About these
  relationships" expander after the Parameters block renders
  ``correlation_dashboard.CORR_INTRO_GUIDE`` (the five-asset legend +
  why-these-relationships-matter context), and each chart is followed
  by a "How to read this chart" expander rendering two layers — the
  matching ``correlation_dashboard.CORR_GUIDE`` mechanics entry then
  the ``correlation_dashboard.CORR_LOOKFOR_GUIDE`` "what to look for"
  entry under a bold separator heading; a data-table expander
  closes the tab with the wide frame + a CSV download button.  A
  window radio slices post-query (``1M/3M/6M/YTD/1Y/2Y/Max``, default
  ``Max``); configured tickers absent from ``daily_close`` are dropped
  with a warning — never a crash.
* **"Deep Dive"**: the interactive Lightweight Charts candlestick
  explorer (LC-T3).  All data/indicator logic lives in
  ``src/deep_dive.py`` (injection-safe OHLCV SQL over ``daily_close``
  with daily/weekly/monthly aggregation, vectorized WMA/PPO/
  Bollinger/ATR, payload serialization) and rendering goes through the
  project-owned static component ``scripts/lightweight_deep_dive``
  (vendored Lightweight Charts v5.0.8, no CDN).  Chart-first layout —
  the chart owns the main area while every control sits inside a
  collapsed "Deep Dive controls" expander: a symbol selectbox over the
  configured universe (``config.ingestion.tickers``), a
  daily/weekly/monthly timeframe selectbox (daily default), start/end
  date inputs defaulting to the latest 3 years, WMA fast/slow length
  inputs (defaults 4/14), and six independent indicator toggles.
  Fetches go through :func:`cached_fetch_dataframe` (Flight first,
  read-only DuckDB fallback) — no writable connection; empty/failed
  data renders ``st.info``/``st.error``, never an exception.

The Volume tab aggregates ``daily_close`` into weekly bars
(``DATE_TRUNC('week', Date)``, first-Open/last-Close via
``ARRAY_AGG``, ``SUM(Volume)``, ``SUM(trade_money)``, and a
``LAG``-based weekly pct change) and average over the last N *weeks*
per ticker.  Note the weekly deceleration defaults differ from the
daily ones: ``strong_decel=0.50`` / ``decel=0.70`` (the daily tabs use
0.6 / 0.8).

Guides: an "About / How to read these reports" expander inside each
Volume Acceleration/Deceleration tab renders the generic sections of
``docs/report_idea/report_basic.md`` (``BASIC_GUIDE`` — verbatim
except for 3 permanently-stale session-dated lines dropped per PM
approval in F7-T27; the session-specific data tables / named
candidates / "Key Insights" are excluded) followed by the
granularity's guide (``WEEKLY_COMBINED_GUIDE`` /
``DAILY_COMBINED_GUIDE``); other tabs render their source md's
interpretation guide verbatim in an "Interpretation
guide" expander (``DAILY_*_GUIDE`` for the daily tabs, and
``fear_greed_dashboard.FEAR_GREED_GUIDE`` — adapted from
``docs/enhancements/20260920b.md`` — for the Fear & Greed tab; the
Correlation tab instead renders a tab-level "About these
relationships" intro expander (``correlation_dashboard.CORR_INTRO_GUIDE``)
plus a per-chart "How to read this chart" expander after each of its
five charts, each holding two layers — the
``correlation_dashboard.CORR_GUIDE`` mechanics entry followed by the
``correlation_dashboard.CORR_LOOKFOR_GUIDE`` asset-guide "what to look
for" entry).

Every tab's bar chart is drawn through
:func:`_render_ordered_bar_chart` — an Altair bar chart with
``sort=None`` on the nominal ``Ticker`` axis (falling back to
``st.vega_lite_chart`` with an equivalent spec if Altair is ever
unavailable) — so the bars follow the dataframe's row order, i.e. the
query's ``ORDER BY`` (the table's default order), instead of
``st.bar_chart``'s alphabetical category sort.

All interactive widget values are numeric (or drawn from the fixed
``VOLUME_REGIMES`` whitelist), so they are safely formatted into the
SQL text — no quoting/escaping concerns.

Data access mirrors ``scripts/report_top25_active.py``: the running
Arrow Flight service is tried first (``do_get`` with a JSON
``{"sql": ...}`` ticket on
``grpc://{server.flight_host}:{server.flight_port}``, a 5-second
``wait_for_available`` probe, and a 120-second ``FlightCallOptions``
call bound), and any Flight-path failure falls back to a direct
*read-only* DuckDB connection.  When both fail the tab shows
``st.error``.

Two hardening behaviours on top of that:

* **Caching.**  The UI path fetches through an ``st.cache_data``
  wrapper keyed on ``(sql, flight_location, db_path)`` with a TTL of
  ``_CACHE_TTL_S`` seconds, so a widget rerun that leaves the SQL text
  unchanged does not re-query the Flight server / DuckDB.  Each tab
  also has a "Refresh data" button that clears the cache explicitly.
* **Inverted-threshold warnings.**  The generated ``CASE`` checks the
  *strong* RVOL bounds first, so thresholds only behave as labelled
  when ``strong_accel >= accel`` and ``strong_decel <= decel``.
  ``find_threshold_inversions`` reports each misordering and the UI
  surfaces it as a non-blocking ``st.warning`` on the tabs that expose
  the threshold widgets (the tab still renders — warn, don't refuse).

The module is importable and unit-testable *without* the Streamlit
runtime: the SQL builder functions (:func:`build_top25_sql`,
:func:`build_accel_sql`, :func:`build_weekly_combined_sql`,
:func:`build_weekly_history_sql`), the
threshold helper
(:func:`find_threshold_inversions`), the data fetch
(:func:`fetch_dataframe`), the xlsx serializer
(:func:`dataframe_to_xlsx_bytes`) and the bar-chart spec builders
(:func:`_ordered_bar_spec`, :func:`_build_ordered_bar_chart`) are plain
functions; ``streamlit`` (and ``altair``) is only imported inside the
UI code paths — the
``st.cache_data`` wrapper is likewise built lazily via
``_build_cached_fetch(st)`` / ``_get_cached_fetch(st)`` so tests can
exercise the cache-key derivation with a fake ``st``.

Launch with:

    streamlit run scripts/report_app.py
"""

from __future__ import annotations

import io
import json
import logging
import math
import os
import re
import sys
from pathlib import Path
from typing import List, Optional, Sequence

# Ensure src/ is importable regardless of the caller's working
# directory (mirrors scripts/daily_load_once.py /
# scripts/report_top25_active.py).
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _REPO_ROOT)

_CONFIG_PATH = os.path.join(_REPO_ROOT, "src", "config.yaml")

import duckdb
import pandas as pd
import pyarrow.flight as flight

from src.config import PipelineConfig

logger = logging.getLogger(__name__)

# Short probe answering "is the Flight service up?" — kept small so a
# stopped service does not stall the app before the direct read-only
# fallback takes over (mirrors report_top25_active).
_FLIGHT_CONNECT_TIMEOUT_S = 5

# Bound on the do_get call itself so a wedged-but-connected server
# cannot hang the app forever.  120 s mirrors the server's own
# query_timeout_seconds default (src/config.py ServerConfig).
_FLIGHT_GET_TIMEOUT_S = 120

# Padding added to each auto-sized xlsx column so content is not flush
# against the cell edge in Excel.
_WIDTH_PADDING = 2

# TTL for the st.cache_data wrapper: bounds how long a widget rerun may
# serve data fetched before the underlying table changed.  Five minutes
# keeps interactive tweaking snappy while still picking up fresh data
# after a daily load; the "Refresh data" buttons clear the cache early.
_CACHE_TTL_S = 300

# ------------------------------------------------------------------
# Report parameter defaults (tunable via the Streamlit widgets).
# ------------------------------------------------------------------
DEFAULT_LOOKBACK = 30          # trailing trading periods per ticker
DEFAULT_LIMIT = 25             # top-N rows for tab A
DEFAULT_STRONG_ACCEL = 2.5     # rvol >= -> 'Strong Acceleration'
DEFAULT_ACCEL = 1.8            # rvol >= -> 'Acceleration'
DEFAULT_DECEL = 0.8            # rvol <= -> 'Deceleration'
DEFAULT_STRONG_DECEL = 0.6     # rvol <= -> 'Strong Deceleration'
DEFAULT_TOP_K = 50             # liquidity filter for tab B

# Weekly deceleration defaults.  The weekly specs use tighter decel
# bounds than the daily report (0.50 / 0.70 vs the daily 0.6 / 0.8),
# so they get their own constants rather than sharing DEFAULT_DECEL /
# DEFAULT_STRONG_DECEL.  The weekly acceleration bounds (2.5 / 1.8),
# the 30-period lookback (now measured in weeks) and the top-K
# liquidity bound (50) intentionally reuse the daily constants.
DEFAULT_WEEKLY_STRONG_DECEL = 0.50  # weekly rvol <= -> 'Strong Deceleration'
DEFAULT_WEEKLY_DECEL = 0.70         # weekly rvol <= -> 'Deceleration'

# Deep Dive tab — fixed desktop-appropriate component height (px).  The
# theme is pinned to "light" inside src.deep_dive.build_chart_payload.
_DEEP_DIVE_CHART_HEIGHT = 760

# Deep Dive control persistence (LC-T5): every control value EXCEPT the
# symbol is mirrored to this JSON file so the user's settings survive
# ticker switches AND full app restarts.  Patchable module attribute so
# tests can redirect it to tmp_path.  All prefs IO errors are swallowed
# — a missing/corrupt file simply means the built-in defaults.
_DEEP_DIVE_PREFS_PATH = Path.home() / ".stock_ingestion" / "deep_dive_prefs.json"

# Widget keys that are persisted (dd_symbol is deliberately excluded).
_DEEP_DIVE_PREFS_KEYS = (
    "dd_timeframe",
    "dd_start",
    "dd_end",
    "dd_wma_fast_len",
    "dd_wma_slow_len",
    "dd_show_wma_fast",
    "dd_show_wma_slow",
    "dd_show_ppo",
    "dd_show_bollinger",
    "dd_show_atr",
    "dd_show_volume_profile",
    "dd_show_willr",
    "dd_show_stoch",
    "dd_show_fundamentals",
)


def _load_deep_dive_prefs() -> dict:
    """Return the persisted Deep Dive prefs dict, ``{}`` on any problem."""
    try:
        raw = json.loads(
            Path(_DEEP_DIVE_PREFS_PATH).read_text(encoding="utf-8")
        )
    except Exception:
        return {}
    if not isinstance(raw, dict):
        return {}
    return {k: v for k, v in raw.items() if k in _DEEP_DIVE_PREFS_KEYS}


def _save_deep_dive_prefs(values: dict) -> None:
    """Write the Deep Dive prefs JSON; every IO/serialization error is
    swallowed — prefs must never break the app."""
    try:
        path = Path(_DEEP_DIVE_PREFS_PATH)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(values, indent=2, sort_keys=True),
            encoding="utf-8",
        )
    except Exception:
        pass

# Fixed whitelist of volume_regime labels the SQL CASE can emit.  The
# tab-A multiselect is restricted to these values and the builder
# validates against them before formatting into SQL text.
VOLUME_REGIMES = (
    "Strong Acceleration",
    "Acceleration",
    "Normal",
    "Deceleration",
    "Strong Deceleration",
)

_TAB_A_SHEET = "Top 25 by Dollar Volume"
_TAB_A_FILENAME = "top25_by_dollar_volume.xlsx"
_TAB_B_SHEET = "Acceleration Candidates"
_TAB_B_FILENAME = "acceleration_candidates.xlsx"
_TAB_WC_SHEET = "Weekly Combined Regimes"
_TAB_WC_FILENAME = "weekly_combined_regimes.xlsx"
_TAB_DC_SHEET = "Daily Combined Regimes"
_TAB_DC_FILENAME = "daily_combined_regimes.xlsx"


# ------------------------------------------------------------------
# SQL builders (pure functions — unit-testable without Streamlit).
# ------------------------------------------------------------------


# YYYY-MM-DD literal validation — as-of dates are formatted into SQL
# text, so anything outside this shape never reaches a query.
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _require_number(name: str, value) -> float:
    """Return ``value`` as a float after rejecting non-numerics.

    Widget values are formatted directly into the SQL text, so only
    real numbers may pass — ``bool`` and non-numeric types raise
    ``ValueError``/``TypeError`` here instead of reaching the query.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number, got {type(value).__name__}")
    return value


def _regime_in_clause(regimes: Optional[Sequence[str]]) -> str:
    """Build an optional ``c.volume_regime IN (...)`` WHERE clause.

    Every label is validated against the fixed ``VOLUME_REGIMES``
    whitelist so only known-safe literals reach the SQL text.  ``None``
    or an empty selection means "no filter" (all regimes shown).
    """
    if not regimes:
        return ""
    unknown = [r for r in regimes if r not in VOLUME_REGIMES]
    if unknown:
        raise ValueError(
            f"Unknown volume_regime value(s): {unknown!r}; "
            f"must be drawn from {list(VOLUME_REGIMES)!r}"
        )
    labels = ", ".join(f"'{r}'" for r in regimes)
    return f"WHERE c.volume_regime IN ({labels})\n"


def build_top25_sql(
    lookback: int = DEFAULT_LOOKBACK,
    limit: int = DEFAULT_LIMIT,
    strong_accel: float = DEFAULT_STRONG_ACCEL,
    accel: float = DEFAULT_ACCEL,
    decel: float = DEFAULT_DECEL,
    strong_decel: float = DEFAULT_STRONG_DECEL,
    regimes: Optional[Sequence[str]] = None,
) -> str:
    """Tab A query — top ``limit`` tickers by latest dollar volume plus
    the RVOL / regime edge metrics.

    Adapted from ``docs/report_idea/report_Acceleration Candidates
    (RVOL significantly above norm).md`` (the file whose *name* says
    "Acceleration Candidates" but whose content is the top-25 report).

    ``lookback`` sets the trailing window used for the per-ticker
    averages; ``strong_accel``/``accel``/``decel``/``strong_decel`` are
    the RVOL regime thresholds; ``regimes`` optionally restricts the
    output to selected ``volume_regime`` labels.
    """
    lookback = int(_require_number("lookback", lookback))
    limit = int(_require_number("limit", limit))
    strong_accel = float(_require_number("strong_accel", strong_accel))
    accel = float(_require_number("accel", accel))
    decel = float(_require_number("decel", decel))
    strong_decel = float(_require_number("strong_decel", strong_decel))
    regime_where = _regime_in_clause(regimes)

    return f"""
WITH trade_money AS (
  SELECT
    Ticker,
    Date,
    Open,
    High,
    Low,
    "Close",
    Volume,
    ((Open + High + Low + "Close") / 4.0) * Volume AS trade_money,
    (("Close" - LAG("Close") OVER (PARTITION BY Ticker ORDER BY Date))
      / NULLIF(LAG("Close") OVER (PARTITION BY Ticker ORDER BY Date), 0)) * 100 AS pct_change
  FROM daily_close
),

-- Last N trading periods per ticker (for averages)
last_n_periods AS (
  SELECT
    Ticker,
    Date,
    trade_money,
    Volume,
    ROW_NUMBER() OVER (PARTITION BY Ticker ORDER BY Date DESC) AS period_rank
  FROM trade_money
),

avg_metrics AS (
  SELECT
    Ticker,
    AVG(trade_money) AS avg_trade_money,
    AVG(Volume)      AS avg_volume
  FROM last_n_periods
  WHERE period_rank <= {lookback}
  GROUP BY Ticker
),

latest_day AS (
  SELECT
    t.Ticker,
    t.Date AS latest_date,
    t."Close" AS latest_close,
    t.Volume AS latest_volume,
    t.trade_money AS latest_trade_money,
    t.pct_change AS latest_pct_change,
    ROW_NUMBER() OVER (PARTITION BY t.Ticker ORDER BY t.Date DESC) AS rn
  FROM trade_money t
),

combined AS (
  SELECT
    l.Ticker,
    l.latest_date,
    l.latest_close,
    ROUND(l.latest_pct_change, 2) AS pct_change,
    l.latest_volume,
    a.avg_volume,
    ROUND(l.latest_volume * 1.0 / NULLIF(a.avg_volume, 0), 2) AS rvol,
    l.latest_trade_money,
    a.avg_trade_money,
    ROUND(l.latest_trade_money * 1.0 / NULLIF(a.avg_trade_money, 0), 2) AS relative_dollar_vol,
    CASE
      WHEN l.latest_volume * 1.0 / NULLIF(a.avg_volume, 0) >= {strong_accel} THEN 'Strong Acceleration'
      WHEN l.latest_volume * 1.0 / NULLIF(a.avg_volume, 0) >= {accel} THEN 'Acceleration'
      WHEN l.latest_volume * 1.0 / NULLIF(a.avg_volume, 0) <= {strong_decel} THEN 'Strong Deceleration'
      WHEN l.latest_volume * 1.0 / NULLIF(a.avg_volume, 0) <= {decel} THEN 'Deceleration'
      ELSE 'Normal'
    END AS volume_regime
  FROM latest_day l
  JOIN avg_metrics a ON l.Ticker = a.Ticker
  WHERE l.rn = 1
),

total_avg AS (
  SELECT SUM(avg_trade_money) AS total_avg_trade_money
  FROM avg_metrics
)

SELECT
  c.Ticker,
  c.latest_date,
  c.latest_close,
  c.pct_change,
  c.latest_volume,
  c.avg_volume,
  c.rvol,
  ROUND(c.latest_trade_money, 0) AS latest_dollar_volume,
  ROUND(c.avg_trade_money, 0) AS avg_dollar_volume,
  c.relative_dollar_vol,
  c.volume_regime,
  ROUND((c.avg_trade_money / t.total_avg_trade_money) * 100, 2) AS pct_of_total_avg_dollar
FROM combined c
CROSS JOIN total_avg t
{regime_where}ORDER BY c.latest_trade_money DESC
LIMIT {limit}
"""


def build_accel_sql(
    lookback: int = DEFAULT_LOOKBACK,
    accel: float = DEFAULT_ACCEL,
    strong_accel: float = DEFAULT_STRONG_ACCEL,
    top_k: int = DEFAULT_TOP_K,
) -> str:
    """Tab B query — acceleration candidates only.

    Adapted from ``docs/report_idea/report_Top 25 by Approximate Dollar
    Volume.md`` (the file whose *name* says "Top 25" but whose content
    is the acceleration-candidates screen): ranks every ticker by
    latest dollar volume, keeps the ``top_k`` most-liquid names, then
    keeps only ``rvol >= accel`` (labelled 'Acceleration', or 'Strong
    Acceleration' when ``rvol >= strong_accel``), ordered by ``rvol``
    descending.
    """
    lookback = int(_require_number("lookback", lookback))
    accel = float(_require_number("accel", accel))
    strong_accel = float(_require_number("strong_accel", strong_accel))
    top_k = int(_require_number("top_k", top_k))

    return f"""
WITH trade_money AS (
  SELECT
    Ticker,
    Date,
    Open,
    High,
    Low,
    "Close",
    Volume,
    ((Open + High + Low + "Close") / 4.0) * Volume AS trade_money,
    (("Close" - LAG("Close") OVER (PARTITION BY Ticker ORDER BY Date))
      / NULLIF(LAG("Close") OVER (PARTITION BY Ticker ORDER BY Date), 0)) * 100 AS pct_change
  FROM daily_close
),

last_n_periods AS (
  SELECT
    Ticker,
    Date,
    trade_money,
    Volume,
    ROW_NUMBER() OVER (PARTITION BY Ticker ORDER BY Date DESC) AS period_rank
  FROM trade_money
),

avg_metrics AS (
  SELECT
    Ticker,
    AVG(trade_money) AS avg_trade_money,
    AVG(Volume)      AS avg_volume
  FROM last_n_periods
  WHERE period_rank <= {lookback}
  GROUP BY Ticker
),

latest_day AS (
  SELECT
    t.Ticker,
    t.Date AS latest_date,
    t."Close" AS latest_close,
    t.Volume AS latest_volume,
    t.trade_money AS latest_trade_money,
    t.pct_change AS latest_pct_change,
    ROW_NUMBER() OVER (PARTITION BY t.Ticker ORDER BY t.Date DESC) AS rn
  FROM trade_money t
),

combined AS (
  SELECT
    l.Ticker,
    l.latest_date,
    l.latest_close,
    ROUND(l.latest_pct_change, 2) AS pct_change,
    l.latest_volume,
    a.avg_volume,
    ROUND(l.latest_volume * 1.0 / NULLIF(a.avg_volume, 0), 2) AS rvol,
    l.latest_trade_money,
    a.avg_trade_money,
    ROUND(l.latest_trade_money * 1.0 / NULLIF(a.avg_trade_money, 0), 2) AS relative_dollar_vol,
    CASE
      WHEN l.latest_volume * 1.0 / NULLIF(a.avg_volume, 0) >= {strong_accel} THEN 'Strong Acceleration'
      WHEN l.latest_volume * 1.0 / NULLIF(a.avg_volume, 0) >= {accel} THEN 'Acceleration'
      ELSE 'Other'
    END AS volume_regime
  FROM latest_day l
  JOIN avg_metrics a ON l.Ticker = a.Ticker
  WHERE l.rn = 1
),

-- Rank all stocks by latest dollar volume first (to keep only liquid names)
ranked_by_dollar AS (
  SELECT
    *,
    ROW_NUMBER() OVER (ORDER BY latest_trade_money DESC) AS dollar_rank
  FROM combined
)

SELECT
  Ticker,
  latest_date,
  latest_close,
  pct_change,
  latest_volume,
  avg_volume,
  rvol,
  ROUND(latest_trade_money, 0) AS latest_dollar_volume,
  ROUND(avg_trade_money, 0) AS avg_dollar_volume,
  relative_dollar_vol,
  volume_regime
FROM ranked_by_dollar
WHERE volume_regime IN ('Acceleration', 'Strong Acceleration')
  AND dollar_rank <= {top_k}
ORDER BY rvol DESC, latest_trade_money DESC
"""


# ------------------------------------------------------------------
# Weekly interpretation guides — verbatim text from the source
# docs/report_idea/report_weekly*.md files, rendered in each weekly
# tab via st.markdown inside an st.expander.
# ------------------------------------------------------------------

# docs/report_idea/report_weekly_trends.md — "Quick Interpretation
# Guide (Combined Report)".
WEEKLY_COMBINED_GUIDE = """\
### Quick Interpretation Guide (Combined Report)

| volume_regime          | Priority | What it usually means                          | Action Bias                     |
|------------------------|----------|------------------------------------------------|---------------------------------|
| **Strong Acceleration**| Highest  | Explosive volume expansion                     | Momentum / Breakout focus      |
| **Acceleration**       | High     | Clearly elevated participation                 | Trend-following                |
| **Deceleration**       | Medium   | Noticeably quieter than normal                 | Caution / Range / Wait         |
| **Strong Deceleration**| High     | Volume has dried up significantly              | Exhaustion or quiet setup      |

**Recommended reading order:**
1. Strong Acceleration names first
2. Then regular Acceleration
3. Then Strong Deceleration
4. Finally regular Deceleration

This single query gives you the complete weekly volume-regime picture among the most liquid stocks every weekend."""


DAILY_COMBINED_GUIDE = """\
### Quick Interpretation Guide (Daily Combined Report)

| volume_regime          | Priority | What it usually means                          | Action Bias                     |
|------------------------|----------|------------------------------------------------|---------------------------------|
| **Strong Acceleration**| Highest  | Explosive single-day volume expansion          | Momentum / Breakout focus      |
| **Acceleration**       | High     | Clearly elevated participation on the day      | Trend-following                |
| **Deceleration**       | Medium   | Noticeably quieter than normal                 | Caution / Range / Wait         |
| **Strong Deceleration**| High     | Daily volume has dried up significantly        | Exhaustion or quiet setup      |

**Recommended reading order:**
1. Strong Acceleration names first
2. Then regular Acceleration
3. Then Strong Deceleration
4. Finally regular Deceleration

This single query gives you the complete daily volume-regime picture among the most liquid stocks after every session."""

# ------------------------------------------------------------------
# Top-level + daily interpretation guides — verbatim text from the
# source docs/report_idea/*.md files.  BASIC_GUIDE renders inside the
# Volume Acceleration/Deceleration tab's "About / How to read these
# reports" expander (combined with WEEKLY_COMBINED_GUIDE above); the
# DAILY_*_GUIDE constants render inside their tabs via
# st.expander("Interpretation guide") + st.markdown, exactly like the
# weekly guide above.
# ------------------------------------------------------------------

# docs/report_idea/report_basic.md — the GENERIC sections only:
# title block + "Purpose & Trading Edge" + "Recommended Usage for
# Edge" + "Methodology Notes" (+ the closing paragraph).  The
# session-specific content — the Sep-11 top-25 data table, the named
# acceleration/deceleration candidates and "Key Insights & Potential
# Trading Edges" — is deliberately excluded.  F7-T27 (PM-approved
# verbatim exception): 3 permanently-stale lines inside the generic
# sections are also deliberately dropped — the "Session: September
# 11, 2026 ..." title-block line, the "Data sources: MarketBeat,
# MarketGrep, ..." paragraph (names sources this app does not use),
# and the "- Markets closed Sep 13 ..." methodology bullet.
BASIC_GUIDE = """\
**Volume Acceleration/Deceleration Edge Report**  
**Focus: Top 25 Active Stocks by Dollar Volume**  

### Purpose & Trading Edge
This report screens the highest **dollar-volume** names (true institutional liquidity leaders) for **volume accelerating or decelerating much faster than normal**.  

**Core idea**:  
- Absolute volume alone is noisy.  
- **Relative Volume (RVOL = today’s volume / average volume)** reveals when flow is genuinely abnormal.  
- Extreme RVOL in high-dollar-volume stocks often precedes or confirms institutional repositioning, breakouts, earnings reactions, or exhaustion.  
- Combine with price action for edges: high-RVOL + strong price = momentum continuation/breakout; high-RVOL + weak price = distribution or reversal risk; unusually low RVOL in a big-name mover can signal lack of conviction.

**Primary filters used**:
- Ranked by dollar volume (Price × Volume).
- RVOL thresholds: Acceleration > 1.8–2.0× (stronger > 2.5×); Deceleration < 0.7×.
- Preference for liquid names (avoid pure micro-cap noise unless dollar volume is meaningful).
- Price change context for directional bias.

### Recommended Usage for Edge
- **Daily process**: Pull top 25–50 dollar volume → calculate RVOL → flag >2× (or >1.8× with strong price) and <0.7×.
- **Confirmation**: Require price structure (break of range, volume climax, etc.) + preferably options flow or news catalyst.
- **Risk management**: Size by dollar volume/liquidity. High-RVOL names can gap; use wider stops or options.
- **Timeframe**: Best for swing (1–5 days) or next-session open reaction. Intraday, monitor for volume tapering (deceleration after acceleration = potential exhaustion).

### Methodology Notes
- Dollar volume prioritizes institutional relevance over pure share volume.
- RVOL uses recent average volume (typically 20–65 day or 3-month depending on source).
- Report is descriptive — not recommendations. Always cross-check live data, news, and your own risk parameters.

This framework systematically surfaces the stocks where volume behavior is *most abnormal* relative to the highest-liquidity names — exactly the condition that historically produces the cleanest short-term trading edges."""

# docs/report_idea/report_Acceleration Candidates (RVOL significantly
# above norm).md — "How to use / interpret the output" + "Recommended
# thresholds" + "Optional enhancements" (the source md for the
# "Daily — Top 25 by Dollar Volume" tab's query).
DAILY_TOP25_GUIDE = """\
### How to use / interpret the output

| Column | Meaning |
|--------|---------|
| `latest_dollar_volume` | Today’s dollar volume (the ranking key for “Top 25 Active”) |
| `rvol` | Relative Volume (today’s volume / 30-day average volume) — **core edge metric** |
| `relative_dollar_vol` | Same idea but on dollar volume |
| `volume_regime` | Auto-classified: Strong Acceleration / Acceleration / Normal / Deceleration / Strong Deceleration |
| `pct_of_total_avg_dollar` | Same as your original report (share of average dollar volume) |

### Recommended thresholds (you can adjust in the `CASE`)
- **Strong Acceleration**: RVOL ≥ 2.5
- **Acceleration**: RVOL ≥ 1.8
- **Deceleration**: RVOL ≤ 0.8
- **Strong Deceleration**: RVOL ≤ 0.6

### Optional enhancements you can add easily

1. **Filter only Acceleration / Strong Acceleration** (for the edge watchlist):
```sql
-- add at the end before ORDER BY
WHERE c.volume_regime IN ('Acceleration', 'Strong Acceleration')
```

2. **Add more price context** (e.g. distance from 20-day high):
```sql
-- inside trade_money CTE or a new CTE
MAX("Close") OVER (PARTITION BY Ticker ORDER BY Date ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) AS high_20d
```

3. **Change lookback** from 30 to 20 periods: just change `period_rank <= 30` to `<= 20`."""

# docs/report_idea/report_Top 25 by Approximate Dollar Volume.md —
# "Key points of this query" + the closing tweak paragraph (the source
# md for the "Daily — Acceleration Candidates" tab's query).
DAILY_ACCEL_GUIDE = """\
### Key points of this query

- **Only Acceleration Candidates**: Filters strictly to `rvol >= 1.8` (and highlights `>= 2.5` as Strong Acceleration).
- **Top 50 liquidity filter**: First ranks *all* stocks by latest dollar volume, then keeps only those in the top 50 before applying the RVOL filter. This cleanly excludes thin-volume stocks.
- Keeps the same style and CTEs as your original base report.
- Ordered by strongest RVOL first (best acceleration signal), then by dollar volume.

You can tighten the threshold easily (e.g. change `1.8` to `2.0` or `2.5` if you only want the strongest signals)."""


# ------------------------------------------------------------------
# Weekly SQL builder — the docs/report_idea/report_weekly_trends.md
# combined query (the accel/decel variants were removed with the
# legacy weekly tabs).  The prologue is shared weekly-bar plumbing
# (daily_base -> weekly_bars -> weekly_with_change -> last_n_weeks ->
# avg_metrics -> latest_week); the builder then adds its combined CASE,
# the dollar_rank liquidity filter, and its own ordering.
# ------------------------------------------------------------------


def _weekly_cte_prefix(lookback: int, as_of: Optional[str] = None) -> str:
    """Return the shared weekly CTE prologue (through ``latest_week``).

    ``lookback`` bounds the trailing number of *weeks* averaged in
    ``avg_metrics`` — it is a validated int by the time it gets here,
    so it is safe to format into the SQL text.  ``as_of`` is an
    optional ``YYYY-MM-DD`` bound applied at ``daily_base``, so the
    whole aggregation — weekly bars, lookback averages AND the
    "latest" week — reflects only data available on or before that
    date (the Volume tab's as-of-week control).  ``None`` keeps the
    historical behaviour (data through the latest bar).
    """
    as_of_clause = ""
    if as_of is not None:
        if not isinstance(as_of, str) or not _ISO_DATE_RE.fullmatch(as_of):
            raise ValueError(
                f"as_of must be a 'YYYY-MM-DD' date string, got {as_of!r}"
            )
        as_of_clause = f"\n  WHERE Date <= '{as_of}'"
    return f"""
WITH daily_base AS (
  SELECT
    Ticker,
    Date,
    Open,
    High,
    Low,
    "Close",
    Volume,
    ((Open + High + Low + "Close") / 4.0) * Volume AS trade_money
  FROM daily_close{as_of_clause}
),

-- Aggregate into weekly bars (weeks start Monday via DATE_TRUNC)
weekly_bars AS (
  SELECT
    Ticker,
    DATE_TRUNC('week', Date) AS week_start,
    MIN(Date) AS week_start_date,
    MAX(Date) AS week_end_date,

    (ARRAY_AGG(Open ORDER BY Date ASC))[1] AS week_open,
    MAX(High) AS week_high,
    MIN(Low) AS week_low,
    (ARRAY_AGG("Close" ORDER BY Date DESC))[1] AS week_close,

    SUM(Volume) AS week_volume,
    SUM(trade_money) AS week_trade_money
  FROM daily_base
  GROUP BY Ticker, DATE_TRUNC('week', Date)
),

-- Add weekly % change
weekly_with_change AS (
  SELECT
    *,
    ((week_close - LAG(week_close) OVER (PARTITION BY Ticker ORDER BY week_start))
      / NULLIF(LAG(week_close) OVER (PARTITION BY Ticker ORDER BY week_start), 0)) * 100 AS week_pct_change
  FROM weekly_bars
),

-- Last N weeks per ticker
last_n_weeks AS (
  SELECT
    Ticker,
    week_start,
    week_trade_money,
    week_volume,
    ROW_NUMBER() OVER (PARTITION BY Ticker ORDER BY week_start DESC) AS week_rank
  FROM weekly_with_change
),

-- Average metrics over the last N weeks
avg_metrics AS (
  SELECT
    Ticker,
    AVG(week_trade_money) AS avg_week_trade_money,
    AVG(week_volume) AS avg_week_volume
  FROM last_n_weeks
  WHERE week_rank <= {lookback}
  GROUP BY Ticker
),

-- Latest completed week
latest_week AS (
  SELECT
    w.*,
    ROW_NUMBER() OVER (PARTITION BY Ticker ORDER BY week_start DESC) AS rn
  FROM weekly_with_change w
)
"""


def build_weekly_combined_sql(
    lookback: int = DEFAULT_LOOKBACK,
    top_k: int = DEFAULT_TOP_K,
    strong_accel: float = DEFAULT_STRONG_ACCEL,
    accel: float = DEFAULT_ACCEL,
    decel: float = DEFAULT_WEEKLY_DECEL,
    strong_decel: float = DEFAULT_WEEKLY_STRONG_DECEL,
    as_of: Optional[str] = None,
) -> str:
    """Weekly combined report — all four non-Normal regimes among the
    ``top_k`` most-liquid names, regime-priority ordering.

    Adapted from ``docs/report_idea/report_weekly_trends.md``:
    ``lookback`` trailing weeks feed the averages; the CASE labels all
    four regimes; the final SELECT filters out 'Normal' and orders by
    regime priority (Strong Acceleration, Acceleration, Strong
    Deceleration, Deceleration) then ``rvol`` descending.
    """
    lookback = int(_require_number("lookback", lookback))
    top_k = int(_require_number("top_k", top_k))
    strong_accel = float(_require_number("strong_accel", strong_accel))
    accel = float(_require_number("accel", accel))
    decel = float(_require_number("decel", decel))
    strong_decel = float(_require_number("strong_decel", strong_decel))

    # ``as_of`` is validated inside ``_weekly_cte_prefix`` where it is
    # formatted into the daily_base bound.

    # NOTE — deliberate deviation from the source md: its own SQL ranks
    # the ORDER BY priorities Deceleration=3 / Strong Deceleration=4,
    # but the same md's interpretation guide gives the recommended
    # reading order as Strong Acceleration -> Acceleration ->
    # Strong Deceleration -> Deceleration.  PM approved matching the
    # guide, so Strong Deceleration ranks third below.
    return (
        _weekly_cte_prefix(lookback, as_of)
        + f""",
combined AS (
  SELECT
    l.Ticker,
    l.week_start,
    l.week_end_date AS latest_week_end,
    l.week_close AS latest_close,
    ROUND(l.week_pct_change, 2) AS pct_change,
    l.week_volume AS latest_volume,
    a.avg_week_volume,
    ROUND(l.week_volume * 1.0 / NULLIF(a.avg_week_volume, 0), 2) AS rvol,
    l.week_trade_money AS latest_dollar_volume,
    a.avg_week_trade_money,
    ROUND(l.week_trade_money * 1.0 / NULLIF(a.avg_week_trade_money, 0), 2) AS relative_dollar_vol,
    CASE
      WHEN l.week_volume * 1.0 / NULLIF(a.avg_week_volume, 0) >= {strong_accel} THEN 'Strong Acceleration'
      WHEN l.week_volume * 1.0 / NULLIF(a.avg_week_volume, 0) >= {accel} THEN 'Acceleration'
      WHEN l.week_volume * 1.0 / NULLIF(a.avg_week_volume, 0) <= {strong_decel} THEN 'Strong Deceleration'
      WHEN l.week_volume * 1.0 / NULLIF(a.avg_week_volume, 0) <= {decel} THEN 'Deceleration'
      ELSE 'Normal'
    END AS volume_regime
  FROM latest_week l
  JOIN avg_metrics a ON l.Ticker = a.Ticker
  WHERE l.rn = 1
),

ranked AS (
  SELECT
    *,
    ROW_NUMBER() OVER (ORDER BY latest_dollar_volume DESC) AS dollar_rank
  FROM combined
)

SELECT
  Ticker,
  week_start,
  latest_week_end,
  latest_close,
  pct_change,
  latest_volume,
  avg_week_volume,
  rvol,
  ROUND(latest_dollar_volume, 0) AS latest_dollar_volume,
  ROUND(avg_week_trade_money, 0) AS avg_dollar_volume,
  relative_dollar_vol,
  volume_regime
FROM ranked
WHERE volume_regime IN (
    'Strong Acceleration',
    'Acceleration',
    'Strong Deceleration',
    'Deceleration'
  )
  AND dollar_rank <= {top_k}
ORDER BY
  -- Priority follows the md's "Recommended reading order" guide
  -- (Strong Deceleration before Deceleration), deliberately
  -- deviating from the md's own SQL which had them swapped.
  CASE volume_regime
    WHEN 'Strong Acceleration' THEN 1
    WHEN 'Acceleration' THEN 2
    WHEN 'Strong Deceleration' THEN 3
    WHEN 'Deceleration' THEN 4
  END,
  rvol DESC
"""
    )


def _daily_cte_prefix(lookback: int, as_of: Optional[str] = None) -> str:
    """Return the shared daily CTE prologue (through ``latest_day``).

    Same shape as :func:`_weekly_cte_prefix` but the "bars" ARE the
    ``daily_close`` rows — no ``DATE_TRUNC`` aggregation.  ``lookback``
    bounds the trailing number of *sessions* averaged in
    ``avg_metrics``; ``as_of`` (optional ``YYYY-MM-DD``) is applied at
    ``daily_base`` so the day bars, lookback averages AND the "latest"
    day all reflect only data on or before that date.
    """
    as_of_clause = ""
    if as_of is not None:
        if not isinstance(as_of, str) or not _ISO_DATE_RE.fullmatch(as_of):
            raise ValueError(
                f"as_of must be a 'YYYY-MM-DD' date string, got {as_of!r}"
            )
        as_of_clause = f"\n  WHERE Date <= '{as_of}'"
    return f"""
WITH daily_base AS (
  SELECT
    Ticker,
    Date,
    Open,
    High,
    Low,
    "Close",
    Volume,
    ((Open + High + Low + "Close") / 4.0) * Volume AS trade_money
  FROM daily_close{as_of_clause}
),

-- Each session IS a bar — alias into the same day_* shape the
-- weekly prefix produces for its week_* bars
daily_bars AS (
  SELECT
    Ticker,
    Date AS day_start,
    Open AS day_open,
    High AS day_high,
    Low AS day_low,
    "Close" AS day_close,
    Volume AS day_volume,
    trade_money AS day_trade_money
  FROM daily_base
),

-- Add daily % change
daily_with_change AS (
  SELECT
    *,
    ((day_close - LAG(day_close) OVER (PARTITION BY Ticker ORDER BY day_start))
      / NULLIF(LAG(day_close) OVER (PARTITION BY Ticker ORDER BY day_start), 0)) * 100 AS day_pct_change
  FROM daily_bars
),

-- Last N sessions per ticker
last_n_days AS (
  SELECT
    Ticker,
    day_start,
    day_trade_money,
    day_volume,
    ROW_NUMBER() OVER (PARTITION BY Ticker ORDER BY day_start DESC) AS day_rank
  FROM daily_with_change
),

-- Average metrics over the last N sessions
avg_metrics AS (
  SELECT
    Ticker,
    AVG(day_trade_money) AS avg_day_trade_money,
    AVG(day_volume) AS avg_day_volume
  FROM last_n_days
  WHERE day_rank <= {lookback}
  GROUP BY Ticker
),

-- Latest session
latest_day AS (
  SELECT
    d.*,
    ROW_NUMBER() OVER (PARTITION BY Ticker ORDER BY day_start DESC) AS rn
  FROM daily_with_change d
)
"""


def build_daily_combined_sql(
    lookback: int = DEFAULT_LOOKBACK,
    top_k: int = DEFAULT_TOP_K,
    strong_accel: float = DEFAULT_STRONG_ACCEL,
    accel: float = DEFAULT_ACCEL,
    decel: float = DEFAULT_WEEKLY_DECEL,
    strong_decel: float = DEFAULT_WEEKLY_STRONG_DECEL,
    as_of: Optional[str] = None,
) -> str:
    """Daily combined report — all four non-Normal regimes among the
    ``top_k`` most-liquid names, regime-priority ordering.

    Same report shape as :func:`build_weekly_combined_sql` with the
    period granularity switched from weeks to sessions: ``lookback``
    trailing sessions feed the averages and the latest session is
    classified.  Output columns carry honest ``day_*`` names
    (``day_start``, ``latest_day``, ``avg_day_volume``) since they
    surface in the Excel/CSV exports; the shared renderer maps them
    onto the same display columns as the weekly report.
    """
    lookback = int(_require_number("lookback", lookback))
    top_k = int(_require_number("top_k", top_k))
    strong_accel = float(_require_number("strong_accel", strong_accel))
    accel = float(_require_number("accel", accel))
    decel = float(_require_number("decel", decel))
    strong_decel = float(_require_number("strong_decel", strong_decel))

    return (
        _daily_cte_prefix(lookback, as_of)
        + f""",
combined AS (
  SELECT
    l.Ticker,
    l.day_start,
    l.day_start AS latest_day,
    l.day_close AS latest_close,
    ROUND(l.day_pct_change, 2) AS pct_change,
    l.day_volume AS latest_volume,
    a.avg_day_volume,
    ROUND(l.day_volume * 1.0 / NULLIF(a.avg_day_volume, 0), 2) AS rvol,
    l.day_trade_money AS latest_dollar_volume,
    a.avg_day_trade_money,
    ROUND(l.day_trade_money * 1.0 / NULLIF(a.avg_day_trade_money, 0), 2) AS relative_dollar_vol,
    CASE
      WHEN l.day_volume * 1.0 / NULLIF(a.avg_day_volume, 0) >= {strong_accel} THEN 'Strong Acceleration'
      WHEN l.day_volume * 1.0 / NULLIF(a.avg_day_volume, 0) >= {accel} THEN 'Acceleration'
      WHEN l.day_volume * 1.0 / NULLIF(a.avg_day_volume, 0) <= {strong_decel} THEN 'Strong Deceleration'
      WHEN l.day_volume * 1.0 / NULLIF(a.avg_day_volume, 0) <= {decel} THEN 'Deceleration'
      ELSE 'Normal'
    END AS volume_regime
  FROM latest_day l
  JOIN avg_metrics a ON l.Ticker = a.Ticker
  WHERE l.rn = 1
),

ranked AS (
  SELECT
    *,
    ROW_NUMBER() OVER (ORDER BY latest_dollar_volume DESC) AS dollar_rank
  FROM combined
)

SELECT
  Ticker,
  day_start,
  latest_day,
  latest_close,
  pct_change,
  latest_volume,
  avg_day_volume,
  rvol,
  ROUND(latest_dollar_volume, 0) AS latest_dollar_volume,
  ROUND(avg_day_trade_money, 0) AS avg_dollar_volume,
  relative_dollar_vol,
  volume_regime
FROM ranked
WHERE volume_regime IN (
    'Strong Acceleration',
    'Acceleration',
    'Strong Deceleration',
    'Deceleration'
  )
  AND dollar_rank <= {top_k}
ORDER BY
  CASE volume_regime
    WHEN 'Strong Acceleration' THEN 1
    WHEN 'Acceleration' THEN 2
    WHEN 'Strong Deceleration' THEN 3
    WHEN 'Deceleration' THEN 4
  END,
  rvol DESC
"""
    )


# ------------------------------------------------------------------
# Threshold sanity helper — pure function, testable without Streamlit.
# ------------------------------------------------------------------


def find_threshold_inversions(
    accel: Optional[float] = None,
    strong_accel: Optional[float] = None,
    decel: Optional[float] = None,
    strong_decel: Optional[float] = None,
) -> List[str]:
    """Return human-readable descriptions of inverted RVOL thresholds.

    The generated ``CASE`` expressions check the *strong* bounds first,
    so the regime labels only behave as labelled when
    ``strong_accel >= accel`` and ``strong_decel <= decel``.  With an
    inverted pair the query silently mislabels rows — e.g.
    ``accel=2.0, strong_accel=1.0`` labels every ``rvol >= 1.0`` name
    'Strong Acceleration' (never plain 'Acceleration'), and on tab B
    the effective filter becomes ``rvol >= strong_accel`` because the
    WHERE clause filters on the regime *label*, not on ``rvol >=
    accel`` directly.  The decel pair is the mirror image.

    Each ``None`` pair is skipped — tab B only uses the acceleration
    pair.  Returns an empty list when nothing is inverted; the caller
    renders one non-blocking ``st.warning`` per returned string.
    """
    inversions: List[str] = []
    if (
        accel is not None
        and strong_accel is not None
        and strong_accel < accel
    ):
        inversions.append(
            f"Inverted thresholds: 'Strong Acceleration' "
            f"(rvol >= {strong_accel:g}) is set BELOW 'Acceleration' "
            f"(rvol >= {accel:g}). The SQL checks the strong bound "
            f"first, so every row with rvol >= {strong_accel:g} is "
            f"labelled 'Strong Acceleration' and the effective "
            f"acceleration floor is {strong_accel:g}, not {accel:g}. "
            f"Set 'Strong Acceleration' >= 'Acceleration'."
        )
    if (
        decel is not None
        and strong_decel is not None
        and strong_decel > decel
    ):
        inversions.append(
            f"Inverted thresholds: 'Strong Deceleration' "
            f"(rvol <= {strong_decel:g}) is set ABOVE 'Deceleration' "
            f"(rvol <= {decel:g}). The SQL checks the strong bound "
            f"first, so every row with rvol <= {strong_decel:g} is "
            f"labelled 'Strong Deceleration' and the effective "
            f"deceleration bound is {strong_decel:g}, not {decel:g}. "
            f"Set 'Strong Deceleration' <= 'Deceleration'."
        )
    return inversions


# ------------------------------------------------------------------
# Data access — Flight first, direct read-only DuckDB fallback.
# ------------------------------------------------------------------


def _query_via_flight(location: str, sql: str) -> pd.DataFrame:
    """Run ``sql`` through the Flight service's ``do_get``.

    Sends a JSON ``{"sql": ...}`` ticket — the same contract the
    Flight server's ``do_get`` implements — after a short
    ``wait_for_available`` probe.  The call is bounded by
    ``_FLIGHT_GET_TIMEOUT_S`` so a wedged server cannot hang the app.
    Raises on any failure; the caller decides whether to fall back.
    """
    client = flight.FlightClient(location)
    client.wait_for_available(timeout=_FLIGHT_CONNECT_TIMEOUT_S)
    ticket = flight.Ticket(json.dumps({"sql": sql}).encode("utf-8"))
    options = flight.FlightCallOptions(timeout=_FLIGHT_GET_TIMEOUT_S)
    reader = client.do_get(ticket, options=options)
    return reader.read_all().to_pandas()


def _query_via_duckdb(db_path: str, sql: str) -> pd.DataFrame:
    """Run ``sql`` on a direct *read-only* DuckDB connection.

    Only usable when no process holds the database write lock (i.e.
    the Flight service / ingestion daemon is not running).
    """
    conn = duckdb.connect(db_path, read_only=True)
    try:
        return conn.execute(sql).df()
    finally:
        conn.close()


def _fetch_dataframe_uncached(
    sql: str, location: str, db_path: str
) -> Optional[pd.DataFrame]:
    """Fetch report rows: Flight first, direct read-only DB second.

    ``location`` is the ``grpc://host:port`` Flight endpoint and
    ``db_path`` the fallback DuckDB file — kept as plain strings (not
    the config object) so the ``st.cache_data`` cache key stays small
    and deterministic.  Returns ``None`` when both paths fail (each
    failure is logged); the UI turns that into ``st.error``.
    """
    try:
        return _query_via_flight(location, sql)
    except Exception as exc:
        logger.warning(
            "Flight server at %s unreachable or query failed (%s); "
            "falling back to a direct read-only DuckDB query.",
            location,
            exc,
        )

    try:
        return _query_via_duckdb(db_path, sql)
    except Exception:
        logger.exception(
            "Direct read-only DuckDB query also failed "
            "(write lock held or database unavailable)."
        )
        return None


def fetch_dataframe(
    sql: str, config: PipelineConfig
) -> Optional[pd.DataFrame]:
    """Uncached fetch for callers outside the Streamlit UI path.

    Same Flight-first / read-only-fallback logic as the cached UI path,
    minus ``st.cache_data`` — kept public so tests and any non-Streamlit
    caller can exercise the fetch without the cache layer.
    """
    location = (
        f"grpc://{config.server.flight_host}:{config.server.flight_port}"
    )
    return _fetch_dataframe_uncached(sql, location, config.db_path)


# ------------------------------------------------------------------
# Query-result caching (st.cache_data, built lazily in the UI path).
# ------------------------------------------------------------------

# Per-process holder for the lazily-built cached fetch.  ``None`` until
# the first UI run builds it — keeps ``import report_app`` free of any
# streamlit dependency.
_CACHED_FETCH = None


def _build_cached_fetch(st):
    """Return an ``st.cache_data``-wrapped fetch keyed on the SQL text.

    The wrapper's cache key is ``(sql, location, db_path)``: identical
    SQL against the same targets is served from memory for up to
    ``_CACHE_TTL_S`` seconds, so widget reruns that leave the generated
    SQL unchanged do not re-query the Flight server / DuckDB.  ``st``
    is passed in (never imported at module level) so tests can supply a
    fake ``cache_data`` and exercise the key derivation directly.
    """

    @st.cache_data(ttl=_CACHE_TTL_S, show_spinner=False)
    def _cached(
        sql: str, location: str, db_path: str
    ) -> Optional[pd.DataFrame]:
        return _fetch_dataframe_uncached(sql, location, db_path)

    return _cached


def _get_cached_fetch(st):
    """Return the process-wide cached fetch, building it on first use.

    The ``st.cache_data`` wrapper must be created once and reused
    across reruns — re-decorating on every rerun would build a fresh,
    empty cache each time and never hit.  ``.clear()`` on the returned
    callable empties the cache (wired to the "Refresh data" buttons).
    """
    global _CACHED_FETCH
    if _CACHED_FETCH is None:
        _CACHED_FETCH = _build_cached_fetch(st)
    return _CACHED_FETCH


# Per-process holder for the lazily-built cached fundamentals fetch
# (LC-T9) — same lazy-singleton pattern as ``_CACHED_FETCH`` above so
# ``import report_app`` stays free of any streamlit dependency.
_CACHED_FUNDAMENTALS_FETCH = None


class _FundamentalsNotCached(Exception):
    """Carries a non-OK ``FetchResult`` out of the cache wrapper.

    Raising inside the ``st.cache_data`` body keeps the failure out of
    the cache (exceptions are never cached), so a transient 503 retries
    on the next rerun; the production fetch_fn converts it back.
    """

    def __init__(self, result):
        super().__init__(getattr(result, "status", "non-OK"))
        self.result = result


def _build_cached_fundamentals_fetch(st):
    """Return an ``st.cache_data``-wrapped fundamentals fetch keyed on
    ``(base_url, ticker, timeout_seconds)``.

    Only OK results are cached — a non-OK result raises
    :class:`_FundamentalsNotCached` from inside the wrapper so the
    cache never stores it.  ``deep_dive_fundamentals`` is imported
    lazily here (never at module import) to keep this module
    importable without streamlit-side effects.
    """
    import deep_dive_fundamentals as _fundamentals_client

    @st.cache_data(ttl=_CACHE_TTL_S, show_spinner=False)
    def _cached(base_url: str, ticker: str, timeout_seconds: float):
        result = _fundamentals_client.fetch_fundamentals(
            ticker, base_url=base_url, timeout=timeout_seconds
        )
        if getattr(result, "status", None) != _fundamentals_client.OK:
            raise _FundamentalsNotCached(result)
        return result

    return _cached


def _get_cached_fundamentals_fetch(st):
    """Return the process-wide cached fundamentals fetch, building it
    on first use (mirrors :func:`_get_cached_fetch`)."""
    global _CACHED_FUNDAMENTALS_FETCH
    if _CACHED_FUNDAMENTALS_FETCH is None:
        _CACHED_FUNDAMENTALS_FETCH = _build_cached_fundamentals_fetch(st)
    return _CACHED_FUNDAMENTALS_FETCH


def _production_fundamentals_fetch_fn(st, config):
    """Production ``fetch_fn(ticker) -> FetchResult`` for the Deep Dive
    fundamentals panel: the cached client call keyed on the configured
    ``(base_url, ticker, timeout_seconds)``, converting the wrapper's
    non-OK raise back into the ``FetchResult`` it carried."""
    fundamentals = getattr(config, "fundamentals", None)
    base_url = getattr(fundamentals, "base_url", "") or ""
    timeout_seconds = getattr(fundamentals, "timeout_seconds", 3.0)
    cached = _get_cached_fundamentals_fetch(st)

    def _fetch(ticker):
        try:
            return cached(base_url, ticker, timeout_seconds)
        except _FundamentalsNotCached as exc:
            return exc.result

    return _fetch


def _production_fundamentals_metadata_fn(st, config):
    """Production ``metadata_fn(ticker) -> dict | None`` fallback: the
    local ``company_metadata`` row for the ticker, or ``None``.

    The symbol is validated before it is formatted into the SQL text;
    every failure (bad symbol, query error, empty result) is swallowed
    to ``None`` — the panel is best-effort and must never break.
    """
    import re

    symbol_re = re.compile(r"^[A-Z0-9.\-]{1,20}$")

    def _metadata(ticker):
        if not isinstance(ticker, str) or not symbol_re.fullmatch(ticker):
            return None
        try:
            frame = cached_fetch_dataframe(
                st,
                "SELECT company_name, sector, industry, quote_type "
                f"FROM company_metadata WHERE ticker = '{ticker}'",
                config,
            )
            if frame is None or frame.empty:
                return None
            row = frame.iloc[0]
            values = row.to_dict() if hasattr(row, "to_dict") else dict(row)
        except Exception:
            return None
        return {
            key: values.get(key)
            for key in ("company_name", "sector", "industry", "quote_type")
        }

    return _metadata


def cached_fetch_dataframe(
    st, sql: str, config: PipelineConfig
) -> Optional[pd.DataFrame]:
    """``fetch_dataframe`` through the ``st.cache_data`` layer.

    The cache key derives from the SQL text plus the connection
    targets, so a widget rerun that leaves the SQL unchanged is served
    from cache; any changed widget value produces a different SQL
    string and therefore a cache miss.  Results are cached for
    ``_CACHE_TTL_S`` seconds; a ``None`` result (both paths failed) is
    cached too — a transient Flight blip will not re-probe on every
    rerun, and the "Refresh data" button clears it early.
    """
    location = (
        f"grpc://{config.server.flight_host}:{config.server.flight_port}"
    )
    return _get_cached_fetch(st)(sql, location, config.db_path)


# ------------------------------------------------------------------
# xlsx export (in-memory, for st.download_button).
# ------------------------------------------------------------------


def dataframe_to_xlsx_bytes(
    df: pd.DataFrame, sheet_name: str = "Report"
) -> bytes:
    """Serialize ``df`` to xlsx bytes with auto-adjusted column widths.

    Each column's width is set to the maximum rendered content length
    (header included) plus ``_WIDTH_PADDING`` — same convention as
    ``scripts/report_top25_active.py``.
    """
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
        worksheet = writer.sheets[sheet_name]
        # justified: openpyxl exposes no vectorized API for per-column
        # width sizing — each column's cells must be measured one
        # column at a time (small report sheets, negligible cost).
        for column_cells in worksheet.columns:
            max_len = max(
                len(str(cell.value)) if cell.value is not None else 0
                for cell in column_cells
            )
            letter = column_cells[0].column_letter
            worksheet.column_dimensions[letter].width = (
                max_len + _WIDTH_PADDING
            )
    return buffer.getvalue()


# ------------------------------------------------------------------
# Streamlit UI (streamlit is imported lazily so this module stays
# importable and testable without the Streamlit runtime).
# ------------------------------------------------------------------


def _ordered_bar_spec(df: pd.DataFrame, y_col: str) -> dict:
    """Return a self-contained Vega-Lite spec for a bar chart whose
    bars keep ``df`` row order.

    ``"sort": null`` on the nominal ``Ticker`` axis is the key part:
    without it Vega-Lite sorts categories alphabetically, which would
    scramble the query's ``ORDER BY`` (the table's default order).
    The data values are embedded so the spec can be handed straight to
    ``st.vega_lite_chart``.
    """
    return {
        "mark": "bar",
        "data": {
            "values": df[["Ticker", y_col]].to_dict(orient="records")
        },
        "encoding": {
            "x": {"field": "Ticker", "type": "nominal", "sort": None},
            "y": {"field": y_col, "type": "quantitative"},
        },
    }


def _build_ordered_bar_chart(df: pd.DataFrame, y_col: str):
    """Return an ``altair.Chart`` bar chart preserving ``df`` row order.

    ``sort=None`` on the nominal x axis serializes to ``"sort": null``,
    so the bars follow the SQL ``ORDER BY`` (the dataframe's row
    order) rather than Vega-Lite's alphabetical category default.
    ``altair`` is imported lazily — it ships with streamlit, but this
    module stays importable without it (tests may exercise
    :func:`_ordered_bar_spec` instead).
    """
    import altair as alt

    return (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x=alt.X("Ticker:N", sort=None),
            y=alt.Y(f"{y_col}:Q"),
        )
    )


def _render_ordered_bar_chart(st, df: pd.DataFrame, y_col: str) -> None:
    """Render ``df`` as a bar chart in the query's ``ORDER BY`` order.

    ``st.bar_chart`` cannot express this — its nominal x axis always
    sorts alphabetically — so the chart goes through
    ``st.altair_chart`` (Altair ships with streamlit; no extra
    dependency), falling back to ``st.vega_lite_chart`` with the
    equivalent spec if Altair is ever missing.  ``st`` is passed in so
    tests can exercise the helper without the Streamlit runtime.
    """
    try:
        chart = _build_ordered_bar_chart(df, y_col)
    except ImportError:
        st.vega_lite_chart(_ordered_bar_spec(df, y_col), width="stretch")
        return
    st.altair_chart(chart, width="stretch")


def _render_top25_tab(st, config: PipelineConfig) -> None:
    """Tab A — Top 25 by Dollar Volume (+ RVOL/regime edge metrics)."""
    with st.expander("Parameters", expanded=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            lookback = st.number_input(
                "Lookback periods",
                min_value=2,
                max_value=500,
                value=DEFAULT_LOOKBACK,
                step=1,
                key="a_lookback",
            )
            limit = st.number_input(
                "Top-N limit",
                min_value=1,
                max_value=500,
                value=DEFAULT_LIMIT,
                step=1,
                key="a_limit",
            )
        with col2:
            strong_accel = st.number_input(
                "Strong Acceleration RVOL >=",
                min_value=0.0,
                value=DEFAULT_STRONG_ACCEL,
                step=0.1,
                key="a_strong_accel",
            )
            accel = st.number_input(
                "Acceleration RVOL >=",
                min_value=0.0,
                value=DEFAULT_ACCEL,
                step=0.1,
                key="a_accel",
            )
        with col3:
            decel = st.number_input(
                "Deceleration RVOL <=",
                min_value=0.0,
                value=DEFAULT_DECEL,
                step=0.1,
                key="a_decel",
            )
            strong_decel = st.number_input(
                "Strong Deceleration RVOL <=",
                min_value=0.0,
                value=DEFAULT_STRONG_DECEL,
                step=0.1,
                key="a_strong_decel",
            )
        regimes = st.multiselect(
            "Volume regime filter (empty = all)",
            options=list(VOLUME_REGIMES),
            default=list(VOLUME_REGIMES),
            key="a_regimes",
        )
        if st.button("Refresh data", key="a_refresh"):
            _get_cached_fetch(st).clear()

    # Non-blocking warning: an inverted pair silently mislabels rows
    # (the CASE checks the strong bound first), so surface it but still
    # render the tab.
    # justified: at most two warning strings — one per inverted
    # threshold pair; a fixed tiny set, not data iteration.
    for msg in find_threshold_inversions(
        accel=accel,
        strong_accel=strong_accel,
        decel=decel,
        strong_decel=strong_decel,
    ):
        st.warning(msg)

    try:
        sql = build_top25_sql(
            lookback=lookback,
            limit=limit,
            strong_accel=strong_accel,
            accel=accel,
            decel=decel,
            strong_decel=strong_decel,
            regimes=regimes,
        )
    except (TypeError, ValueError) as exc:
        st.error(f"Invalid parameters: {exc}")
        return

    df = cached_fetch_dataframe(st, sql, config)
    if df is None:
        st.error(
            "Could not fetch report data — the Flight server is "
            "unreachable and the direct read-only DuckDB fallback "
            "failed (the database write lock is probably held by "
            "another process, or the database file is unavailable)."
        )
        return

    st.caption(f"{len(df)} row(s)")
    st.dataframe(df, width="stretch")
    if not df.empty and "latest_dollar_volume" in df.columns:
        _render_ordered_bar_chart(st, df, "latest_dollar_volume")
    st.download_button(
        label="Download as Excel",
        data=dataframe_to_xlsx_bytes(df, sheet_name=_TAB_A_SHEET),
        file_name=_TAB_A_FILENAME,
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        key="a_download",
    )
    with st.expander("Interpretation guide"):
        st.markdown(DAILY_TOP25_GUIDE)


def _render_accel_tab(st, config: PipelineConfig) -> None:
    """Tab B — Acceleration Candidates (rvol >= threshold among the
    top-K most-liquid names, ordered by rvol descending)."""
    with st.expander("Parameters", expanded=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            lookback = st.number_input(
                "Lookback periods",
                min_value=2,
                max_value=500,
                value=DEFAULT_LOOKBACK,
                step=1,
                key="b_lookback",
            )
            top_k = st.number_input(
                "Liquidity top-K",
                min_value=1,
                max_value=2000,
                value=DEFAULT_TOP_K,
                step=1,
                key="b_top_k",
            )
        with col2:
            accel = st.number_input(
                "Acceleration RVOL >=",
                min_value=0.0,
                value=DEFAULT_ACCEL,
                step=0.1,
                key="b_accel",
            )
        with col3:
            strong_accel = st.number_input(
                "Strong Acceleration RVOL >=",
                min_value=0.0,
                value=DEFAULT_STRONG_ACCEL,
                step=0.1,
                key="b_strong_accel",
            )
        if st.button("Refresh data", key="b_refresh"):
            _get_cached_fetch(st).clear()

    # Non-blocking warning: with strong_accel < accel the regime-label
    # filter silently becomes rvol >= strong_accel — surface it but
    # still render the tab.
    # justified: at most one warning string for this tab's pair; a
    # fixed tiny set, not data iteration.
    for msg in find_threshold_inversions(
        accel=accel, strong_accel=strong_accel
    ):
        st.warning(msg)

    try:
        sql = build_accel_sql(
            lookback=lookback,
            accel=accel,
            strong_accel=strong_accel,
            top_k=top_k,
        )
    except (TypeError, ValueError) as exc:
        st.error(f"Invalid parameters: {exc}")
        return

    df = cached_fetch_dataframe(st, sql, config)
    if df is None:
        st.error(
            "Could not fetch report data — the Flight server is "
            "unreachable and the direct read-only DuckDB fallback "
            "failed (the database write lock is probably held by "
            "another process, or the database file is unavailable)."
        )
        return

    st.caption(f"{len(df)} row(s)")
    st.dataframe(df, width="stretch")
    if not df.empty and "rvol" in df.columns:
        _render_ordered_bar_chart(st, df, "rvol")
    st.download_button(
        label="Download as Excel",
        data=dataframe_to_xlsx_bytes(df, sheet_name=_TAB_B_SHEET),
        file_name=_TAB_B_FILENAME,
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        key="b_download",
    )
    with st.expander("Interpretation guide"):
        st.markdown(DAILY_ACCEL_GUIDE)


# ------------------------------------------------------------------
# Volume Acceleration/Deceleration tab (EWC-T1; renamed from
# "Weekly — Combined (Enhanced)" when the three legacy weekly tabs
# were deleted after the EWC-T2 verification gate).
#
# Executive/trader presentation of ``build_weekly_combined_sql``.
# Pure builders live at module level so they are import-safe and
# unit-testable without streamlit; every widget key uses the ``wc2_``
# prefix.
# ------------------------------------------------------------------

_WC2_REGIMES = (
    "Strong Acceleration",
    "Acceleration",
    "Strong Deceleration",
    "Deceleration",
)

_WC2_REGIME_ABBREV = {
    "Strong Acceleration": "StrAcc",
    "Acceleration": "Acc",
    "Strong Deceleration": "StrDec",
    "Deceleration": "Dec",
}

_WC2_REGIME_COLORS = {
    "Strong Acceleration": "#137a3f",
    "Acceleration": "#3d9d50",
    "Strong Deceleration": "#b02318",
    "Deceleration": "#d9534f",
}

# Vega-Lite color scale keyed off the same regime labels.
_WC2_REGIME_SCALE = {
    "domain": list(_WC2_REGIMES),
    "range": ["#1a9850", "#66bd63", "#d73027", "#f46d43"],
}

# Sparkline depth for the master-detail card.
_WC2_HISTORY_WEEKS = 30

# Ticker validation for the history query — the symbol is formatted
# into SQL text, so anything outside the whitelist never reaches SQL.
_WC2_TICKER_RE = re.compile(r"^[A-Z0-9.\-]{1,20}$")


def _finite_number(value) -> Optional[float]:
    """Coerce ``value`` to a finite float, else ``None``.

    ``bool``, ``NaN``/``inf`` and non-numerics collapse to ``None`` so
    every display helper below degrades to "N/A" instead of raising.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _abbrev_volume(value) -> str:
    """Human-compact share volume: ``1.16B`` / ``115.7M`` / ``950K``.

    Anything non-finite (None, NaN, inf, bool, str) -> ``"N/A"``.
    """
    number = _finite_number(value)
    if number is None:
        return "N/A"
    sign = "-" if number < 0 else ""
    magnitude = abs(number)
    if magnitude >= 1e9:
        return f"{sign}{magnitude / 1e9:.2f}B"
    if magnitude >= 1e6:
        return f"{sign}{magnitude / 1e6:.1f}M"
    if magnitude >= 1e3:
        return f"{sign}{magnitude / 1e3:.0f}K"
    return f"{sign}{magnitude:.0f}"


def _abbrev_dollar(value) -> str:
    """``_abbrev_volume`` with a ``$`` prefix for dollar amounts."""
    text = _abbrev_volume(value)
    return text if text == "N/A" else f"${text}"


def _signed_pct(value) -> str:
    """``+12.34%`` / ``-1.05%``, ``N/A`` for non-finite input."""
    number = _finite_number(value)
    return "N/A" if number is None else f"{number:+.2f}%"


def _ratio_text(value) -> str:
    """``2.50x`` style ratio text, ``N/A`` for non-finite input."""
    number = _finite_number(value)
    return "N/A" if number is None else f"{number:.2f}x"


def _price_text(value) -> str:
    """``1,234.50`` price text, ``N/A`` for non-finite input."""
    number = _finite_number(value)
    return "N/A" if number is None else f"{number:,.2f}"


def compute_combined_kpis(df: pd.DataFrame) -> dict:
    """Summary KPIs for the enhanced Weekly Combined tab.

    Pure and null-safe: an empty/None frame (or missing columns) yields
    ``None`` fields the renderer formats as ``N/A``.  ``regime_split``
    maps each *present* regime label to its row count, keyed in the
    canonical ``_WC2_REGIMES`` priority order.
    """
    kpis = {
        "rows": 0 if df is None else len(df),
        "regime_split": {},
        "avg_pct_change": None,
        "total_dollar_volume": None,
        "top_ticker": None,
        "top_pct_change": None,
    }
    if df is None or df.empty:
        return kpis
    if "volume_regime" in df.columns:
        counts = df["volume_regime"].value_counts()
        kpis["regime_split"] = {
            r: int(counts[r]) for r in _WC2_REGIMES if counts.get(r, 0)
        }
    if "pct_change" in df.columns:
        series = df["pct_change"].dropna()
        kpis["avg_pct_change"] = _finite_number(df["pct_change"].mean())
        if not series.empty:
            idx = series.idxmax()
            kpis["top_pct_change"] = _finite_number(df.at[idx, "pct_change"])
            if "Ticker" in df.columns:
                kpis["top_ticker"] = df.at[idx, "Ticker"]
    if "latest_dollar_volume" in df.columns:
        kpis["total_dollar_volume"] = _finite_number(
            df["latest_dollar_volume"].sum()
        )
    return kpis


def filter_combined_df(
    df: pd.DataFrame,
    regimes: Optional[Sequence[str]],
    search: Optional[str],
) -> pd.DataFrame:
    """Row-order-preserved filtered copy of the combined report frame.

    ``regimes`` filters ``volume_regime`` by membership (empty/None ->
    no filter); ``search`` is a case-insensitive literal substring match
    on ``Ticker`` (empty/None -> no filter).
    """
    out = df.copy()
    if regimes and "volume_regime" in out.columns:
        out = out[out["volume_regime"].isin(list(regimes))]
    if search and "Ticker" in out.columns:
        out = out[
            out["Ticker"]
            .astype(str)
            .str.contains(search, case=False, na=False, regex=False)
        ]
    return out


def _regime_split_text(split: dict) -> str:
    """``6 Acc · 1 Dec`` compact regime-split text for the KPI strip."""
    parts = [
        f"{split[r]} {_WC2_REGIME_ABBREV[r]}"
        for r in _WC2_REGIMES
        if split.get(r)
    ]
    return " · ".join(parts) if parts else "N/A"


_WC2_DISPLAY_COLUMNS = {
    "Ticker": "Ticker",
    "volume_regime": "Regime",
    "week_start": "Week",
    "latest_close": "Close",
    "pct_change": "Δ %",
    "rvol": "RVOL",
    "relative_dollar_vol": "Rel $Vol",
    "latest_volume": "Volume",
    "latest_dollar_volume": "$ Volume",
    "avg_dollar_volume": "Avg $ Vol",
}

# Daily granularity swaps the period column for day_start -> "Date".
_DC2_DISPLAY_COLUMNS = {
    "Ticker": "Ticker",
    "volume_regime": "Regime",
    "day_start": "Date",
    "latest_close": "Close",
    "pct_change": "Δ %",
    "rvol": "RVOL",
    "relative_dollar_vol": "Rel $Vol",
    "latest_volume": "Volume",
    "latest_dollar_volume": "$ Volume",
    "avg_dollar_volume": "Avg $ Vol",
}


def build_enhanced_display_df(
    df: pd.DataFrame, columns: Optional[dict] = None
) -> pd.DataFrame:
    """Trimmed, renamed, still-numeric frame for the master table.

    Values stay numeric so ``st.dataframe`` column sorting orders by
    magnitude — display formatting and colors are layered on by
    :func:`_enhanced_table_styler` (Streamlit renders Styler text
    formatting/colors but not data bars, so conditional formatting is
    color + weight rather than in-cell bars).  ``latest_week_end`` and
    ``avg_week_volume`` are dropped: the former is constant per run and
    moves to the header caption, the latter is visualised by the
    grouped-volume chart instead.  Missing input columns are skipped.
    ``columns`` overrides the rename map for the daily granularity
    (``_DC2_DISPLAY_COLUMNS``).
    """
    columns = _WC2_DISPLAY_COLUMNS if columns is None else columns
    cols = [c for c in columns if c in df.columns]
    out = df.loc[:, cols].rename(columns=columns).copy()
    if "Week" in out.columns:
        out["Week"] = pd.to_datetime(out["Week"], errors="coerce").dt.date
    return out


def _enhanced_table_styler(
    disp: pd.DataFrame,
    *,
    accel: float,
    strong_accel: float,
    decel: float,
    strong_decel: float,
):
    """``disp.style`` with compact formats + regime/pct/rvol coloring.

    RVOL cells are colored against the *current* widget thresholds so
    the table always agrees with the SQL's own CASE bounds.
    """

    def _regime_style(value):
        color = _WC2_REGIME_COLORS.get(value)
        return f"color: {color}; font-weight: 600" if color else ""

    def _pct_style(value):
        number = _finite_number(value)
        if number is None:
            return ""
        if number > 0:
            return "color: #1a9850"
        if number < 0:
            return "color: #d73027"
        return ""

    def _rvol_style(value):
        number = _finite_number(value)
        if number is None:
            return ""
        if number >= strong_accel:
            return "color: #137a3f; font-weight: 700"
        if number >= accel:
            return "color: #3d9d50; font-weight: 600"
        if number <= strong_decel:
            return "color: #b02318; font-weight: 700"
        if number <= decel:
            return "color: #d9534f; font-weight: 600"
        return ""

    formats = {
        "Week": lambda v: v.strftime("%Y-%m-%d") if hasattr(v, "strftime") else "N/A",
        "Date": lambda v: v.strftime("%Y-%m-%d") if hasattr(v, "strftime") else "N/A",
        "Close": _price_text,
        "Δ %": _signed_pct,
        "RVOL": _ratio_text,
        "Rel $Vol": _ratio_text,
        "Volume": _abbrev_volume,
        "$ Volume": _abbrev_dollar,
        "Avg $ Vol": _abbrev_dollar,
    }
    styler = disp.style.format(
        {k: f for k, f in formats.items() if k in disp.columns}
    )
    if "Regime" in disp.columns:
        styler = styler.map(_regime_style, subset=["Regime"])
    if "Δ %" in disp.columns:
        styler = styler.map(_pct_style, subset=["Δ %"])
    if "RVOL" in disp.columns:
        styler = styler.map(_rvol_style, subset=["RVOL"])
    return styler


def build_weekly_history_sql(
    ticker: str,
    weeks: int = _WC2_HISTORY_WEEKS,
    as_of: Optional[str] = None,
) -> str:
    """Per-ticker weekly OHLC + volume history for the detail-card
    candlestick chart.

    Uses the same ``DATE_TRUNC('week')`` Monday-start bucketing as
    ``_weekly_cte_prefix`` so candle weeks line up with the report's
    own weekly bars.  Returns the newest ``weeks`` weeks DESC — the
    renderer reverses to ASC for display.  ``ticker`` must match the
    ``_WC2_TICKER_RE`` whitelist; anything else raises ``ValueError``
    before it can reach SQL text.  ``as_of`` (optional ``YYYY-MM-DD``)
    bounds the history so the candles end at the selected week.
    """
    if not isinstance(ticker, str) or not _WC2_TICKER_RE.fullmatch(ticker):
        raise ValueError(f"invalid ticker for history query: {ticker!r}")
    weeks = int(_require_number("weeks", weeks))
    if weeks <= 0:
        raise ValueError(f"weeks must be a positive int, got {weeks}")
    where = f"WHERE Ticker = '{ticker}'"
    if as_of is not None:
        if not isinstance(as_of, str) or not _ISO_DATE_RE.fullmatch(as_of):
            raise ValueError(
                f"as_of must be a 'YYYY-MM-DD' date string, got {as_of!r}"
            )
        where += f" AND Date <= '{as_of}'"
    return (
        "SELECT DATE_TRUNC('week', Date) AS week_start, "
        "(ARRAY_AGG(Open ORDER BY Date ASC))[1] AS week_open, "
        "MAX(High) AS week_high, "
        "MIN(Low) AS week_low, "
        'arg_max("Close", Date) AS week_close, '
        "SUM(Volume) AS week_volume "
        f"FROM daily_close {where} "
        f"GROUP BY 1 ORDER BY 1 DESC LIMIT {weeks}"
    )


_WC2_AS_OF_WEEKS_LIMIT = 260


def build_week_list_sql(limit: int = _WC2_AS_OF_WEEKS_LIMIT) -> str:
    """Week-ending dates present in ``daily_close`` for the as-of-week
    dropdown — same ``DATE_TRUNC('week')`` bucketing as the report so
    every listed week maps exactly onto a report period.  Newest
    first; ``limit`` caps how far back the dropdown reaches."""
    limit = int(_require_number("limit", limit))
    if limit <= 0:
        raise ValueError(f"limit must be a positive int, got {limit}")
    return (
        "SELECT MAX(Date) AS week_end "
        "FROM daily_close "
        "GROUP BY DATE_TRUNC('week', Date) "
        f"ORDER BY week_end DESC LIMIT {limit}"
    )


def build_daily_history_sql(
    ticker: str,
    days: int = _WC2_HISTORY_WEEKS,
    as_of: Optional[str] = None,
) -> str:
    """Per-ticker daily OHLC + volume history for the detail-card
    candlestick chart.

    Daily analogue of :func:`build_weekly_history_sql` — the rows ARE
    the ``daily_close`` bars, emitted under ``day_*`` names that the
    shared candlestick spec consumes via its ``pfx`` parameter.
    ``ticker`` must match the ``_WC2_TICKER_RE`` whitelist; ``as_of``
    (optional ``YYYY-MM-DD``) bounds the history so the candles end at
    the selected day.
    """
    if not isinstance(ticker, str) or not _WC2_TICKER_RE.fullmatch(ticker):
        raise ValueError(f"invalid ticker for history query: {ticker!r}")
    days = int(_require_number("days", days))
    if days <= 0:
        raise ValueError(f"days must be a positive int, got {days}")
    where = f"WHERE Ticker = '{ticker}'"
    if as_of is not None:
        if not isinstance(as_of, str) or not _ISO_DATE_RE.fullmatch(as_of):
            raise ValueError(
                f"as_of must be a 'YYYY-MM-DD' date string, got {as_of!r}"
            )
        where += f" AND Date <= '{as_of}'"
    return (
        "SELECT Date AS day_start, "
        "Open AS day_open, "
        "High AS day_high, "
        "Low AS day_low, "
        '"Close" AS day_close, '
        "Volume AS day_volume "
        f"FROM daily_close {where} "
        f"ORDER BY day_start DESC LIMIT {days}"
    )


def build_day_list_sql(limit: int = _WC2_AS_OF_WEEKS_LIMIT) -> str:
    """Session dates present in ``daily_close`` for the daily tab's
    as-of dropdown — DISTINCT (one row per ticker otherwise consumes
    the whole LIMIT on the newest day), newest first; ``limit`` caps
    how far back the dropdown reaches (~1 trading year at the
    default)."""
    limit = int(_require_number("limit", limit))
    if limit <= 0:
        raise ValueError(f"limit must be a positive int, got {limit}")
    return (
        "SELECT DISTINCT Date AS day "
        "FROM daily_close "
        f"ORDER BY day DESC LIMIT {limit}"
    )


def _period_end_options(df, column: str) -> list:
    """``date`` objects for the as-of dropdown, in SQL (DESC) order."""
    if df is None or column not in getattr(df, "columns", []):
        return []
    return (
        pd.to_datetime(df[column], errors="coerce")
        .dropna()
        .dt.date.tolist()
    )


def _week_end_options(weeks_df) -> list:
    """``date`` objects for the as-of dropdown, in SQL (DESC) order."""
    return _period_end_options(weeks_df, "week_end")


# --- Vega-Lite chart specs (pure dicts; data passed separately). ----


def _enhanced_rvol_bar_spec(df: pd.DataFrame, accel: float, strong_accel: float) -> dict:
    """RVOL-per-ticker bars colored by regime, with dashed rule layers
    at the *current* Acceleration and Strong-Acceleration thresholds."""
    return {
        "layer": [
            {
                "mark": {"type": "bar"},
                "encoding": {
                    "x": {
                        "field": "Ticker",
                        "type": "nominal",
                        "sort": None,
                        "axis": {"title": "Ticker", "labelAngle": -45},
                    },
                    "y": {
                        "field": "rvol",
                        "type": "quantitative",
                        "axis": {"title": "RVOL (latest vol / avg vol)"},
                    },
                    "color": {
                        "field": "volume_regime",
                        "type": "nominal",
                        "scale": _WC2_REGIME_SCALE,
                        "legend": {"title": "Regime"},
                    },
                    "tooltip": [
                        {"field": "Ticker", "type": "nominal"},
                        {"field": "rvol", "type": "quantitative", "format": ".2f"},
                        {"field": "volume_regime", "type": "nominal"},
                    ],
                },
            },
            {
                "mark": {
                    "type": "rule",
                    "color": "#3d9d50",
                    "strokeDash": [4, 4],
                    "size": 2,
                },
                "encoding": {"y": {"datum": accel}},
            },
            {
                "mark": {
                    "type": "rule",
                    "color": "#137a3f",
                    "strokeDash": [4, 4],
                    "size": 2,
                },
                "encoding": {"y": {"datum": strong_accel}},
            },
        ],
        "height": 280,
    }


def _enhanced_regime_donut_spec(df: pd.DataFrame) -> dict:
    """Regime-share donut over the filtered rows."""
    return {
        "mark": {"type": "arc", "innerRadius": 45, "outerRadius": 100},
        "encoding": {
            "theta": {"aggregate": "count", "type": "quantitative"},
            "color": {
                "field": "volume_regime",
                "type": "nominal",
                "scale": _WC2_REGIME_SCALE,
                "legend": {"title": "Regime"},
            },
            "tooltip": [
                {"field": "volume_regime", "type": "nominal"},
                {"aggregate": "count", "type": "quantitative", "title": "Rows"},
            ],
        },
        "height": 280,
    }


def _enhanced_quadrant_spec(df: pd.DataFrame) -> dict:
    """pct_change × relative_dollar_vol quadrant scatter, bubbles sized
    by latest_dollar_volume, with dashed guides at x=0 and y=1 so true
    breakouts separate from low-liquidity traps."""
    return {
        "layer": [
            {
                "mark": {"type": "rule", "color": "#999", "strokeDash": [2, 2]},
                "encoding": {"x": {"datum": 0}},
            },
            {
                "mark": {"type": "rule", "color": "#999", "strokeDash": [2, 2]},
                "encoding": {"y": {"datum": 1}},
            },
            {
                "mark": {"type": "circle", "opacity": 0.75},
                "encoding": {
                    "x": {
                        "field": "pct_change",
                        "type": "quantitative",
                        "axis": {"title": "% change"},
                    },
                    "y": {
                        "field": "relative_dollar_vol",
                        "type": "quantitative",
                        "axis": {"title": "Relative $ volume"},
                    },
                    "size": {
                        "field": "latest_dollar_volume",
                        "type": "quantitative",
                        "legend": {"title": "Latest $ vol"},
                    },
                    "color": {
                        "field": "volume_regime",
                        "type": "nominal",
                        "scale": _WC2_REGIME_SCALE,
                        "legend": {"title": "Regime"},
                    },
                    "tooltip": [
                        {"field": "Ticker", "type": "nominal"},
                        {"field": "pct_change", "type": "quantitative", "format": ".2f"},
                        {"field": "relative_dollar_vol", "type": "quantitative", "format": ".2f"},
                        {"field": "latest_dollar_volume", "type": "quantitative", "format": ",.0f"},
                    ],
                },
            },
        ],
        "height": 300,
    }


def _enhanced_volume_grouped_spec(
    df: pd.DataFrame, avg_col: str = "avg_week_volume"
) -> dict:
    """Latest vs average period volume grouped bars via a fold
    transform.  ``avg_col`` names the average column
    (``avg_week_volume`` weekly / ``avg_day_volume`` daily)."""
    return {
        "transform": [
            {
                "fold": ["latest_volume", avg_col],
                "as": ["Measure", "Shares"],
            },
            {
                "calculate": (
                    f'datum.Measure == "latest_volume" ? "Latest" : "Avg"'
                ),
                "as": "Measure",
            },
        ],
        "mark": {"type": "bar"},
        "encoding": {
            "x": {
                "field": "Ticker",
                "type": "nominal",
                "sort": None,
                "axis": {"title": "Ticker", "labelAngle": -45},
            },
            "y": {"field": "Shares", "type": "quantitative", "axis": {"title": "Shares"}},
            "color": {
                "field": "Measure",
                "type": "nominal",
                "scale": {
                    "domain": ["Latest", "Avg"],
                    "range": ["#2a7fd4", "#b8c4cc"],
                },
                "legend": {"title": ""},
            },
            "xOffset": {"field": "Measure", "type": "nominal"},
            "tooltip": [
                {"field": "Ticker", "type": "nominal"},
                {"field": "latest_volume", "type": "quantitative", "format": ",.0f", "title": "Latest"},
                {"field": avg_col, "type": "quantitative", "format": ",.0f", "title": "Avg"},
            ],
        },
        "height": 300,
    }


# Up/down colors for the weekly candles and their volume bars.
_WC2_CANDLE_UP = "#26a69a"
_WC2_CANDLE_DOWN = "#ef5350"


def _enhanced_candlestick_spec(
    hist_df: pd.DataFrame,
    *,
    pfx: str = "week",
    noun: str = "Date",
    axis_title: str = "Close",
) -> dict:
    """OHLC candlesticks over a volume-bar sub-pane (vconcat).

    Vega-Lite has no candlestick mark — the standard recipe layers a
    ``rule`` (low->high wick) under a ``bar`` (open->close body), both
    colored by an up/down condition; the lower panel repeats the same
    coloring on ``{pfx}_volume`` bars.  ``pfx`` selects the field-name
    prefix (``week_*`` / ``day_*``) so both granularities share one
    spec; ``noun``/``axis_title`` carry the period wording into the
    tooltip/axis.  Width is fixed because container sizing is
    unsupported inside ``vconcat``; the x scales resolve shared so the
    panes stay aligned.
    """
    up_down = {
        "condition": {
            "test": f"datum.{pfx}_open < datum.{pfx}_close",
            "value": _WC2_CANDLE_UP,
        },
        "value": _WC2_CANDLE_DOWN,
    }
    x_week = {
        "field": f"{pfx}_start",
        "type": "temporal",
        "axis": {"title": None, "labelAngle": -45, "format": "%b %d"},
    }
    return {
        "vconcat": [
            {
                "width": 300,
                "height": 170,
                "layer": [
                    {
                        "mark": {"type": "rule"},
                        "encoding": {
                            "x": {**x_week, "axis": None},
                            "y": {
                                "field": f"{pfx}_low",
                                "type": "quantitative",
                                "scale": {"zero": False},
                                "axis": {"title": axis_title},
                            },
                            "y2": {"field": f"{pfx}_high"},
                            "color": up_down,
                        },
                    },
                    {
                        "mark": {"type": "bar"},
                        "encoding": {
                            "x": {**x_week, "axis": None},
                            "y": {
                                "field": f"{pfx}_open",
                                "type": "quantitative",
                                "scale": {"zero": False},
                            },
                            "y2": {"field": f"{pfx}_close"},
                            "color": up_down,
                            "tooltip": [
                                {
                                    "field": f"{pfx}_start",
                                    "type": "temporal",
                                    "title": noun,
                                    "format": "%b %d, %Y",
                                },
                                {"field": f"{pfx}_open", "type": "quantitative", "format": ".2f"},
                                {"field": f"{pfx}_high", "type": "quantitative", "format": ".2f"},
                                {"field": f"{pfx}_low", "type": "quantitative", "format": ".2f"},
                                {"field": f"{pfx}_close", "type": "quantitative", "format": ".2f"},
                                {"field": f"{pfx}_volume", "type": "quantitative", "format": ",.0f"},
                            ],
                        },
                    },
                ],
            },
            {
                "width": 300,
                "height": 60,
                "mark": {"type": "bar"},
                "encoding": {
                    "x": x_week,
                    "y": {
                        "field": f"{pfx}_volume",
                        "type": "quantitative",
                        "axis": {"title": "Vol"},
                    },
                    "color": up_down,
                },
            },
        ],
        "spacing": 4,
        "resolve": {"scale": {"x": "shared"}},
    }


def _selected_row_index(selection, row_count: int) -> Optional[int]:
    """Selected row index from an ``st.dataframe`` selection result.

    Defensive: accepts the ``.selection.rows`` object Streamlit returns,
    and any other shape (plain df/None from test fakes) collapses to
    ``None``.  The index is bounds-checked against the filtered frame so
    a selection left over from before a filter change falls back to the
    empty state instead of retargeting another ticker.
    """
    rows = getattr(getattr(selection, "selection", None), "rows", None)
    if not rows or not isinstance(rows, (list, tuple)):
        return None
    try:
        idx = int(rows[0])
    except (TypeError, ValueError, IndexError):
        return None
    return idx if 0 <= idx < row_count else None


# Per-granularity wiring for the shared Volume Acceleration/
# Deceleration renderer — the Weekly and Daily tabs differ only in
# the SQL builders, period column names, labels and widget-key
# prefix; every layout/KPI/chart/export behaviour is shared.
_VOLUME_GRANS = {
    "week": {
        "key_pfx": "wc2_",
        "combined_sql": build_weekly_combined_sql,
        "history_sql": build_weekly_history_sql,
        "list_sql": build_week_list_sql,
        "list_col": "week_end",
        "latest_col": "latest_week_end",
        "avg_vol_col": "avg_week_volume",
        "display_columns": _WC2_DISPLAY_COLUMNS,
        "candle_pfx": "week",
        "candle_noun": "Date",
        "candle_axis": "Close",
        "lookback_label": "Lookback weeks",
        "as_of_label": "As of week ending",
        "as_of_key": "as_of_week",
        "header_label": "Week Ending",
        "lookback_unit": "W",
        "noun": "week",
        "report_noun": "weekly",
        "sheet": _TAB_WC_SHEET,
        "filename": _TAB_WC_FILENAME,
        "csv_name": "weekly_combined_regimes.csv",
        "guide": WEEKLY_COMBINED_GUIDE,
        "history_limit": _WC2_HISTORY_WEEKS,
    },
    "day": {
        "key_pfx": "dc2_",
        "combined_sql": build_daily_combined_sql,
        "history_sql": build_daily_history_sql,
        "list_sql": build_day_list_sql,
        "list_col": "day",
        "latest_col": "latest_day",
        "avg_vol_col": "avg_day_volume",
        "display_columns": _DC2_DISPLAY_COLUMNS,
        "candle_pfx": "day",
        "candle_noun": "Date",
        "candle_axis": "Close",
        "lookback_label": "Lookback days",
        "as_of_label": "As of day ending",
        "as_of_key": "as_of_day",
        "header_label": "Session ending",
        "lookback_unit": "D",
        "noun": "day",
        "report_noun": "daily",
        "sheet": _TAB_DC_SHEET,
        "filename": _TAB_DC_FILENAME,
        "csv_name": "daily_combined_regimes.csv",
        "guide": DAILY_COMBINED_GUIDE,
        "history_limit": _WC2_HISTORY_WEEKS,
    },
}


def _render_volume_combined_tab(st, config: PipelineConfig, g: dict) -> None:
    """Volume Acceleration/Deceleration: executive/trader presentation
    of the combined volume-regimes report (same SQL shape, same
    defaults) at the granularity ``g`` selects — ``_VOLUME_GRANS``
    entry for "week" or "day".

    Layout per ``docs/enhancements/report_app_first_tab_plan.md``:
    header + KPI strip render *above* the collapsed Parameters expander
    via a pre-declared ``top_slot`` container — the param widgets must
    execute before the fetch but the expander belongs below the KPIs
    visually.  Candle history is only fetched on row selection.
    """
    pfx = g["key_pfx"]
    top_slot = st.container()

    with st.expander("Parameters", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            lookback = st.number_input(
                g["lookback_label"],
                min_value=2,
                max_value=260,
                value=DEFAULT_LOOKBACK,
                step=1,
                key=f"{pfx}lookback",
            )
            top_k = st.number_input(
                "Liquidity top-K",
                min_value=1,
                max_value=2000,
                value=DEFAULT_TOP_K,
                step=1,
                key=f"{pfx}top_k",
            )
        with col2:
            strong_accel = st.number_input(
                "Strong Acceleration RVOL >=",
                min_value=0.0,
                value=DEFAULT_STRONG_ACCEL,
                step=0.1,
                key=f"{pfx}strong_accel",
            )
            accel = st.number_input(
                "Acceleration RVOL >=",
                min_value=0.0,
                value=DEFAULT_ACCEL,
                step=0.1,
                key=f"{pfx}accel",
            )
        with col3:
            decel = st.number_input(
                "Deceleration RVOL <=",
                min_value=0.0,
                value=DEFAULT_WEEKLY_DECEL,
                step=0.1,
                key=f"{pfx}decel",
            )
            strong_decel = st.number_input(
                "Strong Deceleration RVOL <=",
                min_value=0.0,
                value=DEFAULT_WEEKLY_STRONG_DECEL,
                step=0.1,
                key=f"{pfx}strong_decel",
            )
        if st.button("Refresh data", key=f"{pfx}refresh"):
            _get_cached_fetch(st).clear()

    # Non-blocking warnings — same inversion check as the legacy tab.
    # justified: at most two warning strings — one per inverted
    # threshold pair; a fixed tiny set, not data iteration.
    for msg in find_threshold_inversions(
        accel=accel,
        strong_accel=strong_accel,
        decel=decel,
        strong_decel=strong_decel,
    ):
        st.warning(msg)

    # Filters row — declared BEFORE the SQL build because the as-of
    # period selectbox feeds the query itself.  The periods dropdown is
    # a separate cached fetch; when it fails the selectbox is skipped
    # and the report behaves exactly as before (latest period).
    periods_df = cached_fetch_dataframe(st, g["list_sql"](), config)
    period_options = _period_end_options(periods_df, g["list_col"])

    filter_left, filter_mid, filter_right = st.columns([2, 1, 1])
    with filter_left:
        regimes = st.multiselect(
            "Regimes",
            list(_WC2_REGIMES),
            default=list(_WC2_REGIMES),
            key=f"{pfx}regime_filter",
        )
    with filter_mid:
        as_of = None
        if period_options:
            chosen = st.selectbox(
                g["as_of_label"],
                period_options,
                index=0,
                format_func=lambda d: d.strftime("%Y/%m/%d"),
                key=f"{pfx}{g['as_of_key']}",
            )
            # Selecting the newest period is the unbounded default —
            # keeps the default SQL (and its cache entry) unchanged.
            if chosen is not None and chosen != period_options[0]:
                as_of = chosen.strftime("%Y-%m-%d")
    with filter_right:
        search = st.text_input(
            "Ticker search", value="", key=f"{pfx}search"
        )

    try:
        sql = g["combined_sql"](
            lookback=lookback,
            top_k=top_k,
            strong_accel=strong_accel,
            accel=accel,
            decel=decel,
            strong_decel=strong_decel,
            as_of=as_of,
        )
    except (TypeError, ValueError) as exc:
        st.error(f"Invalid parameters: {exc}")
        return

    df = cached_fetch_dataframe(st, sql, config)
    if df is None:
        st.error(
            "Could not fetch report data — the Flight server is "
            "unreachable and the direct read-only DuckDB fallback "
            "failed (the database write lock is probably held by "
            "another process, or the database file is unavailable)."
        )
        return
    if df.empty:
        st.info(
            f"No rows matched the current {g['report_noun']} combined "
            "report parameters."
        )
        return

    filtered = filter_combined_df(df, regimes, search)

    kpis = compute_combined_kpis(filtered)
    with top_slot:
        header = []
        latest_col = g["latest_col"]
        if latest_col in df.columns and df[latest_col].notna().any():
            period_end = pd.to_datetime(df[latest_col].max())
            header.append(f"{g['header_label']} {period_end:%b %d, %Y}")
        header.append(f"Lookback {lookback}{g['lookback_unit']}")
        header.append(f"Liquidity Top {top_k}")
        st.caption(" · ".join(header))
        k1, k2, k3, k4, k5 = st.columns(5)
        with k1:
            # Total Screened counts the unfiltered universe — the other
            # four KPIs follow the active filters.
            st.metric("Total Screened", len(df))
        with k2:
            st.metric("Regime Split", _regime_split_text(kpis["regime_split"]))
        with k3:
            st.metric("Avg Pct Change", _signed_pct(kpis["avg_pct_change"]))
        with k4:
            st.metric(
                "Total $ Volume", _abbrev_dollar(kpis["total_dollar_volume"])
            )
        with k5:
            top = (
                f"{kpis['top_ticker']} ({_signed_pct(kpis['top_pct_change'])})"
                if kpis["top_ticker"] is not None
                else "N/A"
            )
            st.metric("Top Performer", top)

    if filtered.empty:
        st.info("No tickers match the current filters.")
        return

    # Strong-Acceleration callout — top filtered row by relative $ vol.
    if "volume_regime" in filtered.columns and "relative_dollar_vol" in filtered.columns:
        strong = filtered[
            (filtered["volume_regime"] == "Strong Acceleration")
            & filtered["relative_dollar_vol"].notna()
        ]
        if not strong.empty:
            row = strong.loc[strong["relative_dollar_vol"].idxmax()]
            st.success(
                f"**{row['Ticker']}** is in Strong Acceleration — "
                f"RVOL {_ratio_text(row.get('rvol'))}, relative $ volume "
                f"{_ratio_text(row['relative_dollar_vol'])}, "
                f"{_signed_pct(row.get('pct_change'))} on the {g['noun']}."
            )

    # Master-detail: sortable table left, detail card right.
    table_col, detail_col = st.columns([2, 1])
    with table_col:
        disp = build_enhanced_display_df(
            filtered, columns=g["display_columns"]
        )
        selection = st.dataframe(
            _enhanced_table_styler(
                disp,
                accel=accel,
                strong_accel=strong_accel,
                decel=decel,
                strong_decel=strong_decel,
            ),
            selection_mode="single-row",
            on_select="rerun",
            width="stretch",
            key=f"{pfx}table",
        )
        st.caption(
            f"RVOL: latest {g['noun']} vol ÷ avg {g['noun']} vol · "
            "Rel $Vol: dollar-volume equivalent · Δ %: "
            f"{g['report_noun']} close-to-close change."
        )
    with detail_col:
        idx = _selected_row_index(selection, len(filtered))
        if idx is None:
            st.caption("Select a row to see detail.")
        else:
            row = filtered.iloc[idx]
            ticker = str(row["Ticker"])
            regime = row.get("volume_regime", "")
            st.markdown(f"### {ticker} — {regime}")
            st.markdown(
                f"**Close** {_price_text(row.get('latest_close'))}  \n"
                f"**Δ {g['noun']}** {_signed_pct(row.get('pct_change'))}  \n"
                f"**RVOL** {_ratio_text(row.get('rvol'))}  \n"
                f"**Rel $ vol** {_ratio_text(row.get('relative_dollar_vol'))}  \n"
                f"**Latest $ volume** {_abbrev_dollar(row.get('latest_dollar_volume'))}"
            )
            try:
                hist = cached_fetch_dataframe(
                    st,
                    g["history_sql"](
                        ticker, g["history_limit"], as_of=as_of
                    ),
                    config,
                )
            except Exception:
                hist = None
            if hist is None or hist.empty:
                st.caption(f"No {g['report_noun']} history available.")
            else:
                st.vega_lite_chart(
                    hist.iloc[::-1],
                    _enhanced_candlestick_spec(
                        hist,
                        pfx=g["candle_pfx"],
                        noun=g["candle_noun"],
                        axis_title=g["candle_axis"],
                    ),
                    width="stretch",
                )

    # Charts: RVOL bar + regime donut, then quadrant + grouped volume.
    chart_l, chart_r = st.columns([2, 1])
    if {"Ticker", "rvol", "volume_regime"} <= set(filtered.columns):
        with chart_l:
            st.vega_lite_chart(
                filtered,
                _enhanced_rvol_bar_spec(filtered, accel, strong_accel),
                width="stretch",
            )
    if "volume_regime" in filtered.columns:
        with chart_r:
            st.vega_lite_chart(
                filtered, _enhanced_regime_donut_spec(filtered), width="stretch"
            )
    chart2_l, chart2_r = st.columns(2)
    if {"Ticker", "pct_change", "relative_dollar_vol", "latest_dollar_volume", "volume_regime"} <= set(
        filtered.columns
    ):
        with chart2_l:
            st.vega_lite_chart(
                filtered, _enhanced_quadrant_spec(filtered), width="stretch"
            )
    if {"Ticker", "latest_volume", g["avg_vol_col"]} <= set(filtered.columns):
        with chart2_r:
            st.vega_lite_chart(
                filtered,
                _enhanced_volume_grouped_spec(
                    filtered, avg_col=g["avg_vol_col"]
                ),
                width="stretch",
            )

    # Exports stay on the RAW df (parity with the legacy tab + EWC-T2
    # gate); the copy-list follows the filtered rows.
    dl_l, dl_m, dl_r = st.columns([1, 1, 2])
    with dl_l:
        st.download_button(
            label="Download as Excel",
            data=dataframe_to_xlsx_bytes(df, sheet_name=g["sheet"]),
            file_name=g["filename"],
            mime=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            key=f"{pfx}download",
        )
    with dl_m:
        st.download_button(
            label="Download as CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name=g["csv_name"],
            mime="text/csv",
            key=f"{pfx}csv_download",
        )
    with dl_r:
        if "Ticker" in filtered.columns:
            st.code(",".join(filtered["Ticker"].astype(str)))
    # The former top-level "About" section lives inside this tab
    # (combined with the report's interpretation guide) so it no
    # longer renders on every tab.
    with st.expander("About / How to read these reports"):
        st.markdown(BASIC_GUIDE)
        st.markdown(g["guide"])


def _render_weekly_combined_enhanced_tab(st, config: PipelineConfig) -> None:
    """Weekly Volume Acceleration/Deceleration — weekly granularity of
    :func:`_render_volume_combined_tab`."""
    _render_volume_combined_tab(st, config, _VOLUME_GRANS["week"])


def _render_daily_combined_enhanced_tab(st, config: PipelineConfig) -> None:
    """Daily Volume Acceleration/Deceleration — daily granularity of
    :func:`_render_volume_combined_tab`."""
    _render_volume_combined_tab(st, config, _VOLUME_GRANS["day"])


# ------------------------------------------------------------------
# Predefined Scan tab — curated Bollinger Band crossover scans.
#
# Two scans share one SQL shape: the bullish query is the one from
# ``scripts/query_stock_ingestion_bullish_crossover_bollinger.py``
# (prior bar closed at/below the lower band, latest bar closed back
# above it on an up candle); the bearish scan mirrors it at the upper
# band (prior close at/above upper band, latest close back below it on
# a down candle).  Both run at weekly or daily granularity over
# ``daily_close``.  Selecting a table row pushes the ticker into the
# Deep Dive tab's ``dd_symbol`` widget and fires a client-side click
# on the "Deep Dive" tab header — Streamlit has no server-side tab
# switch, so the jump goes through a zero-height component.
# ------------------------------------------------------------------

_PDS_BAND_LEN = 20      # Bollinger window, bars
_PDS_BAND_WIDTH = 2.0   # band half-width, standard deviations
_PDS_HISTORY_BARS = 30  # detail-card candle depth

_PDS_DIRECTIONS = ("bullish", "bearish")
_PDS_GRANULARITIES = ("week", "day")

# Deep Dive hand-off: ``dd_symbol`` is the Deep Dive symbol selectbox's
# session_state key; ``_pds_jump_pending`` arms the client-side tab
# click rendered at the end of the scan tab.
_PDS_JUMP_FLAG = "_pds_jump_pending"
_DEEP_DIVE_TAB_LABEL = "Deep Dive"


def _pds_queue_deep_dive(st, ticker: str) -> None:
    """Hand ``ticker`` to the Deep Dive symbol selectbox and arm the
    client-side tab jump.

    The scan tab renders before Deep Dive in :func:`main`, so setting
    ``dd_symbol`` here lands before that widget is instantiated in the
    same run — the selectbox picks the pushed value up immediately.
    The pending flag is consumed at the end of the scan-tab render.
    """
    st.session_state["dd_symbol"] = ticker
    st.session_state[_PDS_JUMP_FLAG] = True


def _inject_deep_dive_jump(st) -> None:
    """Click the "Deep Dive" tab header from the client side.

    ``st.tabs`` offers no server-side switch, so a tiny script is
    inlined via ``st.html(unsafe_allow_javascript=True)`` (not
    iframed — ``window.parent`` is the app document) to find the tab
    header by its label and click it.  The click is
    retried for ~3 s: the iframe mounts while Streamlit is still
    committing the rerun's render, during which the tab headers are
    disabled — a one-shot click fired that early is silently
    swallowed.  Repeated clicks on an already-active tab are harmless.
    Fail-safe: the button in the detail card always lets the user
    open the tab manually.
    """
    label = json.dumps(_DEEP_DIVE_TAB_LABEL)
    st.html(
        "<script>(function(){"
        f"var label = {label}, tries = 0;"
        "var timer = setInterval(function(){"
        "tries++;"
        'var tabs = window.parent.document.querySelectorAll('
        '\'button[data-baseweb="tab"]\');'
        "for (var i = 0; i < tabs.length; i++) {"
        "if (tabs[i].innerText.trim() === label) { tabs[i].click(); }"
        "}"
        "if (tries >= 30) clearInterval(timer);"
        "}, 100);"
        "})();</script>",
        unsafe_allow_javascript=True,
    )


def build_bollinger_scan_sql(
    direction: str = "bullish",
    granularity: str = "week",
    length: int = _PDS_BAND_LEN,
    width: float = _PDS_BAND_WIDTH,
    as_of: Optional[str] = None,
) -> str:
    """Latest-bar Bollinger Band crossover scan over ``daily_close``.

    ``direction="bullish"`` reproduces
    ``scripts/query_stock_ingestion_bullish_crossover_bollinger.py``:
    the previous bar closed at/below the lower band and the latest bar
    closed back above it on an up candle.  ``direction="bearish"`` is
    the mirror at the upper band.  ``granularity="week"`` aggregates
    sessions into Monday-start weekly bars (``date_trunc``);
    ``"day"`` runs the identical logic on session bars.  ``as_of``
    (``YYYY-MM-DD``, validated) bounds the scan to data available on
    or before that date — the tab's as-of control.

    Output columns: ``ticker``, ``bar_start``, ``last_trade_date``,
    ``bar_open``/``bar_high``/``bar_low``/``bar_close``, the three
    bands, ``bar_pct_change`` (close vs open of the signal bar) and
    ``band_gap_pct`` (how far the close finished beyond the crossed
    band).  Ordered by ``bar_pct_change`` descending (bullish) or
    ascending (bearish) so the strongest signals come first.
    """
    if direction not in _PDS_DIRECTIONS:
        raise ValueError(
            f"direction must be one of {_PDS_DIRECTIONS}; got {direction!r}"
        )
    if granularity not in _PDS_GRANULARITIES:
        raise ValueError(
            f"granularity must be one of {_PDS_GRANULARITIES}; "
            f"got {granularity!r}"
        )
    length = int(_require_number("length", length))
    if not 5 <= length <= 120:
        raise ValueError(f"length must be in [5, 120]; got {length}")
    width = float(_require_number("width", width))
    if not 0 < width <= 10:
        raise ValueError(f"width must be in (0, 10]; got {width}")
    as_of_clause = ""
    if as_of is not None:
        if not isinstance(as_of, str) or not _ISO_DATE_RE.fullmatch(as_of):
            raise ValueError(
                f"as_of must be a 'YYYY-MM-DD' date string, got {as_of!r}"
            )
        as_of_clause = f"\n      AND trade_date <= '{as_of}'"

    if granularity == "week":
        bars_cte = """bars AS (
    SELECT
        ticker,
        date_trunc('week', trade_date) AS bar_start,
        MAX(trade_date) AS last_trade_date,
        arg_min(open_px, trade_date) AS bar_open,
        MAX(high_px) AS bar_high,
        MIN(low_px) AS bar_low,
        arg_max(close_px, trade_date) AS bar_close
    FROM daily_clean
    GROUP BY ticker, date_trunc('week', trade_date)
)"""
    else:
        bars_cte = """bars AS (
    SELECT
        ticker,
        trade_date AS bar_start,
        trade_date AS last_trade_date,
        open_px AS bar_open,
        high_px AS bar_high,
        low_px AS bar_low,
        close_px AS bar_close
    FROM daily_clean
)"""

    if direction == "bullish":
        conditions = """bar_close > bar_open            -- bullish candle
  AND prev_bar_close <= prev_lower_band -- was at/below prior lower band
  AND bar_close > lower_band            -- closed back above lower band"""
        gap_expr = "(bar_close - lower_band) / NULLIF(lower_band, 0) * 100"
        order_dir = "DESC"
    else:
        conditions = """bar_close < bar_open            -- bearish candle
  AND prev_bar_close >= prev_upper_band -- was at/above prior upper band
  AND bar_close < upper_band            -- closed back below upper band"""
        gap_expr = "(upper_band - bar_close) / NULLIF(upper_band, 0) * 100"
        order_dir = "ASC"

    win = f"ROWS BETWEEN {length - 1} PRECEDING AND CURRENT ROW"
    return f"""
WITH daily_clean AS (
    SELECT
        CAST("Date" AS DATE) AS trade_date,
        "Ticker" AS ticker,
        CAST("Open" AS DOUBLE) AS open_px,
        CAST("High" AS DOUBLE) AS high_px,
        CAST("Low" AS DOUBLE) AS low_px,
        CAST("Close" AS DOUBLE) AS close_px
    FROM daily_close
    WHERE CAST("Date" AS DATE) <= CURRENT_DATE{as_of_clause}
),

{bars_cte},

bb AS (
    SELECT
        *,
        AVG(bar_close) OVER (
            PARTITION BY ticker ORDER BY bar_start {win}
        ) AS mid_band,
        STDDEV_SAMP(bar_close) OVER (
            PARTITION BY ticker ORDER BY bar_start {win}
        ) AS band_std,
        LAG(bar_close) OVER (
            PARTITION BY ticker ORDER BY bar_start
        ) AS prev_bar_close
    FROM bars
),

signals AS (
    SELECT
        *,
        mid_band + {width} * band_std AS upper_band,
        mid_band - {width} * band_std AS lower_band,
        LAG(mid_band - {width} * band_std) OVER (
            PARTITION BY ticker ORDER BY bar_start
        ) AS prev_lower_band,
        LAG(mid_band + {width} * band_std) OVER (
            PARTITION BY ticker ORDER BY bar_start
        ) AS prev_upper_band,
        COUNT(*) OVER (
            PARTITION BY ticker ORDER BY bar_start {win}
        ) AS n_bars
    FROM bb
),

ranked AS (
    SELECT
        *,
        MAX(bar_start) OVER (PARTITION BY ticker) AS latest_bar_start
    FROM signals
)

SELECT
    ticker,
    bar_start,
    last_trade_date,
    ROUND(bar_open, 4)  AS bar_open,
    ROUND(bar_high, 4)  AS bar_high,
    ROUND(bar_low, 4)   AS bar_low,
    ROUND(bar_close, 4) AS bar_close,
    ROUND(lower_band, 4) AS lower_band,
    ROUND(mid_band, 4)   AS mid_band,
    ROUND(upper_band, 4) AS upper_band,
    ROUND((bar_close - bar_open) / NULLIF(bar_open, 0) * 100, 2)
        AS bar_pct_change,
    ROUND({gap_expr}, 2) AS band_gap_pct
FROM ranked
WHERE n_bars >= {length}
  AND bar_start = latest_bar_start      -- latest available bar per ticker
  AND {conditions}
ORDER BY bar_pct_change {order_dir}, ticker;
"""


_PDS_GRANS = {
    "week": {
        "label": "Weekly",
        "list_sql": build_week_list_sql,
        "list_col": "week_end",
        "bar_label": "Week",
        "history_sql": build_weekly_history_sql,
        "history_limit": _PDS_HISTORY_BARS,
        "candle_pfx": "week",
        "noun": "week",
        "pct_title": "Weekly Δ %",
    },
    "day": {
        "label": "Daily",
        "list_sql": build_day_list_sql,
        "list_col": "day",
        "bar_label": "Date",
        "history_sql": build_daily_history_sql,
        "history_limit": _PDS_HISTORY_BARS,
        "candle_pfx": "day",
        "noun": "day",
        "pct_title": "Daily Δ %",
    },
}

_PDS_SCANS = {
    "bullish": {
        "key_pfx": "pds_bul_",
        "title": "Bullish — Lower Band Crossover",
        "band_col": "lower_band",
        "band_label": "Lower band",
        "gap_label": "% above lower",
        "color": "#1a9850",
        "sheet": "Bullish BB Crossover",
        "filename": "bollinger_bullish_crossover.xlsx",
        "csv_name": "bollinger_bullish_crossover.csv",
        "top_label": "Strongest reversal",
        "empty": "No bullish lower-band crossovers on the latest bar.",
    },
    "bearish": {
        "key_pfx": "pds_bea_",
        "title": "Bearish — Upper Band Crossover",
        "band_col": "upper_band",
        "band_label": "Upper band",
        "gap_label": "% below upper",
        "color": "#d73027",
        "sheet": "Bearish BB Crossover",
        "filename": "bollinger_bearish_crossover.xlsx",
        "csv_name": "bollinger_bearish_crossover.csv",
        "top_label": "Sharpest breakdown",
        "empty": "No bearish upper-band crossovers on the latest bar.",
    },
}

_PDS_DISPLAY_COLUMNS = {
    "ticker": "Ticker",
    "bar_start": "Period",
    "bar_close": "Close",
    "bar_pct_change": "Δ %",
    "band_gap_pct": "Band gap %",
    "lower_band": "Lower",
    "mid_band": "Mid",
    "upper_band": "Upper",
}

# Cap on rendered signal rows — each row is a live widget grid (one
# "→" button per row), so pathological signal counts stay snappy.
_PDS_MAX_ROWS = 200

# Column proportions for the signal grid — the last narrow column
# holds the "→" Deep-Dive button.
_PDS_ROW_WIDTHS = (1.0, 1.0, 0.9, 0.8, 0.9, 0.9, 0.9, 0.9, 0.55)


def build_scan_display_df(df: pd.DataFrame, bar_label: str = "Week") -> pd.DataFrame:
    """Trimmed, renamed, still-numeric frame for the scan table.

    Same contract as :func:`build_enhanced_display_df` — values stay
    numeric so column sorting orders by magnitude; formatting is
    layered on by :func:`_scan_table_styler`.  The period column takes
    the granularity's label (``Week`` / ``Date``).
    """
    cols = [c for c in _PDS_DISPLAY_COLUMNS if c in df.columns]
    out = df.loc[:, cols].rename(columns=_PDS_DISPLAY_COLUMNS).copy()
    if "Period" in out.columns:
        out = out.rename(columns={"Period": bar_label})
    if bar_label in out.columns:
        out[bar_label] = pd.to_datetime(out[bar_label], errors="coerce").dt.date
    return out


def _scan_table_styler(disp: pd.DataFrame, date_col: str = "Week"):
    """``disp.style`` with compact formats + signed-pct coloring."""

    def _pct_style(value):
        number = _finite_number(value)
        if number is None:
            return ""
        if number > 0:
            return "color: #1a9850"
        if number < 0:
            return "color: #d73027"
        return ""

    formats = {
        date_col: (
            lambda v: v.strftime("%Y-%m-%d") if hasattr(v, "strftime") else "N/A"
        ),
        "Close": _price_text,
        "Δ %": _signed_pct,
        "Band gap %": _signed_pct,
        "Lower": _price_text,
        "Mid": _price_text,
        "Upper": _price_text,
    }
    styler = disp.style.format(
        {k: f for k, f in formats.items() if k in disp.columns}
    )
    if "Δ %" in disp.columns:
        styler = styler.map(_pct_style, subset=["Δ %"])
    return styler


def compute_scan_kpis(df: pd.DataFrame, direction: str = "bullish") -> dict:
    """Summary KPIs for a scan frame — pure and null-safe.

    ``top_ticker``/``top_pct`` pick the strongest signal: max
    ``bar_pct_change`` for bullish, min for bearish.
    """
    kpis = {
        "rows": 0 if df is None else len(df),
        "avg_pct": None,
        "avg_gap": None,
        "top_ticker": None,
        "top_pct": None,
    }
    if df is None or df.empty or "bar_pct_change" not in df.columns:
        return kpis
    series = df["bar_pct_change"].dropna()
    if series.empty:
        return kpis
    kpis["avg_pct"] = _finite_number(series.mean())
    if "band_gap_pct" in df.columns:
        kpis["avg_gap"] = _finite_number(df["band_gap_pct"].mean())
    idx = series.idxmax() if direction == "bullish" else series.idxmin()
    kpis["top_pct"] = _finite_number(df.at[idx, "bar_pct_change"])
    if "ticker" in df.columns:
        kpis["top_ticker"] = df.at[idx, "ticker"]
    return kpis


def _sort_scan_df(
    df: pd.DataFrame, sort_label: str, direction: str
) -> pd.DataFrame:
    """Apply the section's sort control to the signal frame.

    ``Signal strength`` keeps the query's significance order (Δ % best
    first — descending for bullish, ascending for bearish); the other
    options are explicit user picks.  Vectorized — returns a sorted
    copy-like view without touching ``df``.
    """
    if sort_label == "Band gap %" and "band_gap_pct" in df.columns:
        return df.sort_values(
            "band_gap_pct", ascending=False, na_position="last"
        )
    if sort_label == "Ticker A–Z" and "ticker" in df.columns:
        return df.sort_values("ticker", na_position="last")
    if "bar_pct_change" in df.columns:
        return df.sort_values(
            "bar_pct_change",
            ascending=(direction == "bearish"),
            na_position="last",
        )
    return df


def _scan_date_text(value) -> str:
    """``YYYY-MM-DD`` text for a signal row's period cell."""
    return (
        value.strftime("%Y-%m-%d") if hasattr(value, "strftime") else str(value)
    )


def _scan_bar_spec(df: pd.DataFrame, y_col: str, y_title: str, color: str) -> dict:
    """Ordered bar spec (query ``ORDER BY`` row order) for a scan
    metric, single directional color."""
    return {
        "mark": {"type": "bar"},
        "encoding": {
            "x": {
                "field": "ticker",
                "type": "nominal",
                "sort": None,
                "axis": {"title": "Ticker", "labelAngle": -45},
            },
            "y": {
                "field": y_col,
                "type": "quantitative",
                "axis": {"title": y_title},
            },
            "color": {"value": color},
            "tooltip": [
                {"field": "ticker", "type": "nominal"},
                {"field": "bar_close", "type": "quantitative", "format": ".2f"},
                {"field": y_col, "type": "quantitative", "format": "+.2f"},
            ],
        },
        "height": 260,
    }


PREDEFINED_SCAN_GUIDE = """\
**What this tab scans.**  Two curated Bollinger Band crossover scans
run over the full ``daily_close`` universe on the latest completed bar:

* **Bullish — Lower Band Crossover** (mean-reversion long): the
  *previous* bar closed at or below the lower band and the *latest*
  bar closed back above it on an up candle.
* **Bearish — Upper Band Crossover** (mean-reversion short /
  breakdown): the mirror — the previous bar closed at or above the
  upper band and the latest bar closed back below it on a down candle.

Bands are an N-bar SMA ± Kσ of closes (defaults 20 and 2.0, tunable
under *Parameters*).  *Band gap %* is how far the close finished
beyond the crossed band; *Δ %* is the signal bar's open→close move.

**Granularity and as-of.**  *Weekly* aggregates sessions into
Monday-start weeks (slower, less noise — the original scan);
*Daily* runs the same crossover on session bars (earlier, noisier).
*As of* bounds the scan to data available on or before that date —
the newest option is the latest loaded session (last Friday when the
data is current), so the default always reflects the freshest bar.

**Using it.**  Click the **→** button at the end of a row to open
that ticker in the **Deep Dive** tab (chart, indicators,
fundamentals).  Crossovers work best in
ranging markets — confirm against trend, volume and nearby support/
resistance before acting; a crossover late in a strong trend often
marks continuation rather than reversal.
"""


def _render_bollinger_scan_section(
    st,
    config: PipelineConfig,
    direction: str,
    gran_key: str,
    *,
    length: int,
    width: float,
    as_of: Optional[str],
    search: Optional[str],
) -> None:
    """One Bollinger-crossover scan panel (KPIs, signal grid, detail
    card, charts, exports) for ``direction`` at granularity
    ``gran_key`` (``_PDS_GRANS`` key).  A row's "→" button hands the
    ticker to the Deep Dive tab."""
    scan = _PDS_SCANS[direction]
    gran = _PDS_GRANS[gran_key]
    pfx = scan["key_pfx"]

    try:
        sql = build_bollinger_scan_sql(
            direction=direction,
            granularity=gran_key,
            length=length,
            width=width,
            as_of=as_of,
        )
    except (TypeError, ValueError) as exc:
        st.error(f"Invalid parameters: {exc}")
        return

    df = cached_fetch_dataframe(st, sql, config)
    if df is None:
        st.error(
            "Could not fetch scan data — the Flight server is "
            "unreachable and the direct read-only DuckDB fallback "
            "failed (the database write lock is probably held by "
            "another process, or the database file is unavailable)."
        )
        return
    if df.empty:
        st.info(scan["empty"])
        return

    filtered = df
    if search and "ticker" in df.columns:
        filtered = df[
            df["ticker"]
            .astype(str)
            .str.contains(search, case=False, na=False, regex=False)
        ]

    kpis = compute_scan_kpis(filtered, direction)
    if "last_trade_date" in df.columns and df["last_trade_date"].notna().any():
        as_of_text = pd.to_datetime(df["last_trade_date"].max()).strftime(
            "%Y/%m/%d"
        )
    else:
        as_of_text = "N/A"
    st.caption(
        f"As of {as_of_text} · {gran['label']} · "
        f"{length}-bar ± {width}σ · {len(df)} signal(s)"
    )
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("Signals", len(df))
    with k2:
        st.metric("Avg Δ %", _signed_pct(kpis["avg_pct"]))
    with k3:
        st.metric("Avg band gap", _signed_pct(kpis["avg_gap"]))
    with k4:
        top = (
            f"{kpis['top_ticker']} ({_signed_pct(kpis['top_pct'])})"
            if kpis["top_ticker"] is not None
            else "N/A"
        )
        st.metric(scan["top_label"], top)

    if filtered.empty:
        st.info("No tickers match the current filters.")
        return

    # Master-detail: signal grid left (each row ends in a "→" button
    # that opens the ticker in Deep Dive — st.dataframe's own selection
    # checkbox can't be moved to the last column or restyled), detail
    # card right.
    sel_key = f"{pfx}sel_ticker"
    table_col, detail_col = st.columns([3, 1])
    bar_label = gran["bar_label"]
    with table_col:
        sort_label = st.selectbox(
            "Sort by",
            ("Signal strength", "Band gap %", "Ticker A–Z"),
            index=0,
            key=f"{pfx}sort",
        )
        shown = _sort_scan_df(filtered, sort_label, direction).head(
            _PDS_MAX_ROWS
        )
        headers = (
            "Ticker",
            bar_label,
            "Close",
            "Δ %",
            "Band gap %",
            "Lower",
            "Mid",
            "Upper",
            "",
        )
        hdr = st.columns(_PDS_ROW_WIDTHS)
        # justified: nine fixed header cells — one markdown per column,
        # not data iteration.
        for cell, label in zip(hdr, headers):
            cell.markdown(f"**{label}**" if label else "")
        # justified: one widget row per signal — st.dataframe cannot
        # host a per-row button, so the grid must be materialized row
        # by row (capped at _PDS_MAX_ROWS).
        for _, row in shown.iterrows():
            ticker = str(row["ticker"])
            cells = st.columns(_PDS_ROW_WIDTHS)
            values = (
                ticker,
                _scan_date_text(row.get("bar_start")),
                _price_text(row.get("bar_close")),
                _signed_pct(row.get("bar_pct_change")),
                _signed_pct(row.get("band_gap_pct")),
                _price_text(row.get("lower_band")),
                _price_text(row.get("mid_band")),
                _price_text(row.get("upper_band")),
            )
            for cell, val in zip(cells[:-1], values):
                cell.markdown(val)
            if cells[-1].button(
                "→",
                key=f"{pfx}go_{ticker}",
                help=f"Open {ticker} in Deep Dive",
                width="content",
            ):
                _pds_queue_deep_dive(st, ticker)
                st.session_state[sel_key] = ticker
        if len(filtered) > len(shown):
            st.caption(
                f"Showing first {len(shown)} of {len(filtered)} signals."
            )
        st.caption(
            "→ opens the ticker in the **Deep Dive** tab. "
            "Band gap %: close beyond the crossed band · Δ %: "
            "signal bar open→close."
        )

    with detail_col:
        selected = st.session_state.get(sel_key)
        if (
            selected is None
            or "ticker" not in filtered.columns
            or not (filtered["ticker"].astype(str) == selected).any()
        ):
            st.caption("Click → on a row — the ticker opens in Deep Dive.")
        else:
            row = filtered[filtered["ticker"].astype(str) == selected].iloc[0]
            ticker = str(row["ticker"])
            st.markdown(f"### {ticker} — {scan['title']}")
            st.markdown(
                f"**Close** {_price_text(row.get('bar_close'))}  \n"
                f"**Δ {gran['noun']}** {_signed_pct(row.get('bar_pct_change'))}  \n"
                f"**{scan['band_label']}** "
                f"{_price_text(row.get(scan['band_col']))}  \n"
                f"**{scan['gap_label']}** {_signed_pct(row.get('band_gap_pct'))}  \n"
                f"**Mid band** {_price_text(row.get('mid_band'))}"
            )
            try:
                hist = cached_fetch_dataframe(
                    st,
                    gran["history_sql"](
                        ticker, gran["history_limit"], as_of=as_of
                    ),
                    config,
                )
            except Exception:
                hist = None
            if hist is None or hist.empty:
                st.caption(f"No {gran['noun']} history available.")
            else:
                st.vega_lite_chart(
                    hist.iloc[::-1],
                    _enhanced_candlestick_spec(
                        hist,
                        pfx=gran["candle_pfx"],
                        noun="Date",
                        axis_title="Close",
                    ),
                    width="stretch",
                )
            if st.button(
                f"Open {ticker} in Deep Dive →", key=f"{pfx}dd_open"
            ):
                _pds_queue_deep_dive(st, ticker)

    # Charts: signal-bar Δ % and band gap per ticker, query order.
    chart_l, chart_r = st.columns(2)
    if {"ticker", "bar_pct_change"} <= set(filtered.columns):
        with chart_l:
            st.vega_lite_chart(
                filtered,
                _scan_bar_spec(
                    filtered,
                    "bar_pct_change",
                    gran["pct_title"],
                    scan["color"],
                ),
                width="stretch",
            )
    if {"ticker", "band_gap_pct"} <= set(filtered.columns):
        with chart_r:
            st.vega_lite_chart(
                filtered,
                _scan_bar_spec(
                    filtered,
                    "band_gap_pct",
                    scan["gap_label"],
                    scan["color"],
                ),
                width="stretch",
            )

    dl_l, dl_m, dl_r = st.columns([1, 1, 2])
    with dl_l:
        st.download_button(
            label="Download as Excel",
            data=dataframe_to_xlsx_bytes(df, sheet_name=scan["sheet"]),
            file_name=scan["filename"],
            mime=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            key=f"{pfx}download",
        )
    with dl_m:
        st.download_button(
            label="Download as CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name=scan["csv_name"],
            mime="text/csv",
            key=f"{pfx}csv_download",
        )
    with dl_r:
        if "ticker" in filtered.columns:
            st.code(",".join(filtered["ticker"].astype(str)))


def _render_predefined_scan_tab(st, config: PipelineConfig) -> None:
    """Predefined Scan — third tab: curated Bollinger Band crossover
    scans (bullish/bearish sub-tabs) with a shared granularity / as-of
    / search filter row and a shared Parameters expander."""
    filter_l, filter_m, filter_r = st.columns([1, 1, 2])
    with filter_l:
        gran_label = st.radio(
            "Granularity",
            ("Weekly", "Daily"),
            index=0,
            horizontal=True,
            key="pds_gran",
        )
    gran_key = {"Weekly": "week", "Daily": "day"}[gran_label]
    gran = _PDS_GRANS[gran_key]

    # The as-of options come from the data (period-ending dates), so
    # the dropdown only offers sessions that actually exist.
    periods_df = cached_fetch_dataframe(st, gran["list_sql"](), config)
    period_options = _period_end_options(periods_df, gran["list_col"])

    with filter_m:
        as_of = None
        if period_options:
            chosen = st.selectbox(
                "As of",
                period_options,
                index=0,
                format_func=lambda d: d.strftime("%Y/%m/%d"),
                key="pds_as_of",
            )
            # Newest option = latest loaded session = the unbounded
            # default (keeps the default SQL/cache entry unchanged).
            if chosen is not None and chosen != period_options[0]:
                as_of = chosen.strftime("%Y-%m-%d")
    with filter_r:
        search = st.text_input(
            "Ticker search", value="", key="pds_search"
        )

    with st.expander("Parameters", expanded=False):
        p1, p2, _p3 = st.columns(3)
        with p1:
            length = st.number_input(
                "Bollinger length (bars)",
                min_value=5,
                max_value=120,
                value=_PDS_BAND_LEN,
                step=1,
                key="pds_len",
            )
        with p2:
            width = st.number_input(
                "Band width (σ)",
                min_value=0.5,
                max_value=5.0,
                value=_PDS_BAND_WIDTH,
                step=0.1,
                key="pds_width",
            )
        if st.button("Refresh data", key="pds_refresh"):
            _get_cached_fetch(st).clear()

    scan_bull, scan_bear = st.tabs(
        [
            "Bullish — Lower Band Crossover",
            "Bearish — Upper Band Crossover",
        ]
    )
    with scan_bull:
        _render_bollinger_scan_section(
            st,
            config,
            "bullish",
            gran_key,
            length=length,
            width=width,
            as_of=as_of,
            search=search,
        )
    with scan_bear:
        _render_bollinger_scan_section(
            st,
            config,
            "bearish",
            gran_key,
            length=length,
            width=width,
            as_of=as_of,
            search=search,
        )

    # Consume the jump flag armed by a row click / Deep Dive button and
    # click the Deep Dive tab header on the client.
    if st.session_state.get(_PDS_JUMP_FLAG):
        st.session_state[_PDS_JUMP_FLAG] = False
        _inject_deep_dive_jump(st)

    with st.expander("About / How to read these scans"):
        st.markdown(PREDEFINED_SCAN_GUIDE)


def _render_market_breadth_tab(st, config: PipelineConfig) -> None:
    """Market Breadth — the 5-panel breadth dashboard ported from the
    legacy ``breadth_builder02.py``.

    All SQL / indicator math / figure construction lives in
    ``scripts/breadth_dashboard.py`` (imported lazily — it in turn
    lazy-imports ``plotly`` inside ``build_breadth_figure``, so this
    module stays importable without plotly).  Both queries go through
    :func:`cached_fetch_dataframe` like every other tab; the
    trailing-years cutoff is applied *post-query* in pandas because
    the SMA_200 / 252-day lookback windows need pre-cutoff history.
    """
    import breadth_dashboard

    with st.expander("Parameters", expanded=True):
        years = st.number_input(
            "Years of history (0 = all data)",
            min_value=0,
            max_value=30,
            value=config.reports.market_breadth_years,
            step=1,
            key="mb_years",
        )
        if st.button("Refresh data", key="mb_refresh"):
            _get_cached_fetch(st).clear()

    breadth_df = cached_fetch_dataframe(
        st, breadth_dashboard.build_breadth_sql(), config
    )
    if breadth_df is None:
        st.error(
            "Could not fetch report data — the Flight server is "
            "unreachable and the direct read-only DuckDB fallback "
            "failed (the database write lock is probably held by "
            "another process, or the database file is unavailable)."
        )
        return
    spy_df = cached_fetch_dataframe(
        st, breadth_dashboard.build_spy_sql(), config
    )
    if spy_df is None:
        st.error(
            "Could not fetch report data — the Flight server is "
            "unreachable and the direct read-only DuckDB fallback "
            "failed (the database write lock is probably held by "
            "another process, or the database file is unavailable)."
        )
        return

    st.caption(
        f"{len(breadth_df)} breadth row(s), {len(spy_df)} SPY row(s)"
    )

    # Same guards as the legacy generator.
    if breadth_df.empty:
        st.error(
            "No breadth data returned from query. Check table name "
            "and columns."
        )
        return
    if spy_df.empty:
        st.error(
            "No SPY data found. Ensure 'SPY' ticker exists in "
            "daily_close table."
        )
        return

    breadth_df, spy_df = breadth_dashboard.filter_years(
        breadth_df, spy_df, int(years)
    )
    spy_df["EMA_50"] = breadth_dashboard.calculate_ema(
        spy_df["Close"], 50
    )
    breadth_df = breadth_dashboard.compute_indicators(breadth_df)
    fig = breadth_dashboard.build_breadth_figure(
        breadth_df, spy_df, source=config.database.duckdb_filename
    )
    st.plotly_chart(fig, width="stretch")
    with st.expander("Interpretation guide"):
        # The verbatim guide is an HTML grid — st.html embeds it
        # directly; fall back to unsafe markdown on older streamlit.
        if hasattr(st, "html"):
            st.html(breadth_dashboard.BREADTH_GUIDE_HTML)
        else:
            st.markdown(
                breadth_dashboard.BREADTH_GUIDE_HTML,
                unsafe_allow_html=True,
            )


def _render_rrg_tab(st, config: PipelineConfig) -> None:
    """Relative Rotation (RRG) — the animated RRG dashboard ported
    from the legacy ``plot_rrg_chart_gemini10b.py``.

    All presets / SQL / RRG math / figure construction / LLM payload
    building lives in ``scripts/rrg_dashboard.py`` (imported lazily —
    it in turn lazy-imports ``plotly`` and ``scipy``, so this module
    stays importable without them).  The query goes through
    :func:`cached_fetch_dataframe` like every other tab and reads the
    persisted ``weekly_close`` table.

    The preset selectbox offers the seven configured universes plus a
    ``Custom`` ad-hoc option (free-text comma-separated tickers; the
    widgets fall back to period=14 / trail=3 / lookback=3y /
    benchmark=SPY defaults).  Every symbol — preset, custom or
    benchmark — is regex-validated inside ``build_rrg_sql`` before it
    reaches the query text, and requested tickers absent from the
    fetched data are dropped with an ``st.warning``.
    """
    from datetime import date

    import rrg_dashboard

    with st.expander("Parameters", expanded=True):
        preset_name = st.selectbox(
            "RRG preset",
            # "Custom" is LAST so the presets keep their order.
            options=list(rrg_dashboard.RRG_PRESETS) + ["Custom"],
            index=0,
            key="rrg_preset",
        )
        # ``None`` means the ad-hoc "Custom" selection — the widgets
        # fall back to the shared defaults and a free-text input
        # supplies the ticker list.
        preset = rrg_dashboard.RRG_PRESETS.get(preset_name)
        defaults = preset or {
            "period": 14,
            "trail": 3,
            "lookback_years": 3,
            "benchmark": "SPY",
        }
        col1, col2 = st.columns(2)
        with col1:
            period = st.number_input(
                "RRG period",
                min_value=1,
                max_value=104,
                value=int(defaults["period"]),
                step=1,
                key="rrg_period",
            )
            trail = st.number_input(
                "Trail length (weeks)",
                min_value=1,
                max_value=52,
                value=int(defaults["trail"]),
                step=1,
                key="rrg_trail",
            )
        with col2:
            lookback_years = st.number_input(
                "Lookback years",
                min_value=1,
                max_value=30,
                value=int(defaults["lookback_years"]),
                step=1,
                key="rrg_years",
            )
            benchmark = st.text_input(
                "Benchmark ticker",
                value=defaults["benchmark"],
                key="rrg_benchmark",
            )
        as_of_enabled = st.checkbox(
            "Historical snapshot (as-of)",
            value=False,
            key="rrg_as_of_enabled",
            help=(
                "Reconstruct the dashboard as of a past date — the "
                "weekly_close query and the JSON payload are bounded "
                "at the chosen inclusive cutoff (same as the "
                "standalone script's --as-of)."
            ),
        )
        as_of_raw = None
        if as_of_enabled:
            as_of_raw = st.date_input(
                "As-of date (inclusive)",
                value=date.today(),
                max_value=date.today(),
                key="rrg_as_of_date",
                help=(
                    "Inclusive observation-date cutoff. Weekly rows "
                    "after this date are excluded; the last valid "
                    "weekly observation may precede it (a mid-week "
                    "cutoff lands on the prior Friday)."
                ),
            )
        custom_raw = ""
        if preset is None:
            custom_raw = st.text_input(
                "Tickers (comma-separated)",
                placeholder="AAPL,MSFT,NVDA",
                key="rrg_custom_tickers",
                help=(
                    "Free-text ad-hoc universe — symbols are "
                    "uppercased, deduplicated and regex-validated "
                    "(letters, digits, '.' and '-' only) before they "
                    "reach the query."
                ),
            )
        if st.button("Refresh data", key="rrg_refresh"):
            _get_cached_fetch(st).clear()

    if preset is not None:
        tickers = preset["tickers"].split(",")
    else:
        # Custom: split on commas -> strip -> uppercase -> drop
        # empties -> dedupe preserving first-seen order
        # (dict.fromkeys keeps insertion order).
        tickers = list(
            dict.fromkeys(
                t
                for t in (s.strip().upper() for s in custom_raw.split(","))
                if t
            )
        )
        if not tickers:
            st.error(
                "Enter at least one ticker (comma-separated, e.g. "
                "AAPL,MSFT,NVDA) to run a Custom RRG."
            )
            return

    try:
        # ``parse_as_of`` normalizes/validates the widget value (None
        # when the picker is disabled) — the Date<= bound rides inside
        # the SQL text, so the shared cached fetch keys on it and no
        # stale latest-data frame can be reused.
        cutoff = rrg_dashboard.parse_as_of(as_of_raw)
        sql = rrg_dashboard.build_rrg_sql(
            tickers, benchmark, int(lookback_years), cutoff
        )
    except (TypeError, ValueError) as exc:
        st.error(f"Invalid parameters: {exc}")
        return

    df = cached_fetch_dataframe(st, sql, config)
    if df is None:
        st.error(
            "Could not fetch report data — the Flight server is "
            "unreachable and the direct read-only DuckDB fallback "
            "failed (the database write lock is probably held by "
            "another process, or the database file is unavailable)."
        )
        return

    st.caption(f"{len(df)} row(s)")
    if df.empty:
        st.error(
            "No weekly_close data returned for this selection — check "
            "the tickers/benchmark and that the weekly layer has been "
            "built (weekly_refresh action or scripts/refresh_weekly.py)."
        )
        return

    df_pivot = rrg_dashboard.pivot_closes(df)
    try:
        rrg = rrg_dashboard.compute_rrg(
            df_pivot, tickers, benchmark, int(period)
        )
    except ValueError as exc:
        st.error(str(exc))
        return
    # Surface the library's printed drop-warning in the UI: requested
    # tickers absent from the fetched data do not survive compute_rrg.
    dropped = [t for t in tickers if t not in rrg["tickers"]]
    if dropped:
        st.warning(
            f"{len(dropped)} requested ticker(s) absent from the "
            f"fetched weekly_close data — dropped: "
            f"{', '.join(dropped)}"
        )
    if len(rrg["dates"]) <= int(trail):
        st.error(
            f"Only {len(rrg['dates'])} fully-valid weekly bar(s) "
            f"survive the RRG warmup — the trail length "
            f"({int(trail)}) plus the warmup need more history "
            f"(increase lookback years or reduce period/trail)."
        )
        return

    if cutoff is not None:
        last_valid = pd.Timestamp(rrg["dates"][-1]).date()
        st.caption(
            f"Historical cutoff: {cutoff.isoformat()}; last valid "
            f"weekly observation: {last_valid.isoformat()}"
        )
        if len(rrg["dates"]) < 12:
            st.warning(
                f"Only {len(rrg['dates'])} complete RRG weeks are "
                f"available as of {cutoff.isoformat()} — the JSON's "
                "12-week persistence metrics are computed on fewer "
                "than 12 observations."
            )

    fig = rrg_dashboard.build_rrg_figure(
        rrg["clean_ratio"],
        rrg["clean_momo"],
        df_pivot,
        rrg["tickers"],
        benchmark,
        int(trail),
    )
    st.plotly_chart(fig, width="stretch")

    # Latest-position stats — same table the figure's stats row shows
    # (Ticker / Ratio / Momentum / Velocity, sorted by Ratio desc).
    v_vec = (
        (rrg["clean_ratio"].iloc[-1] - rrg["clean_ratio"].iloc[-2]) ** 2
        + (rrg["clean_momo"].iloc[-1] - rrg["clean_momo"].iloc[-2]) ** 2
    ) ** 0.5
    stats = pd.DataFrame(
        {
            "Ticker": rrg["tickers"],
            "RS-Ratio": rrg["clean_ratio"].iloc[-1].values,
            "RS-Momentum": rrg["clean_momo"].iloc[-1].values,
            "Velocity": v_vec.values,
        }
    ).sort_values("RS-Ratio", ascending=False)
    st.dataframe(stats, width="stretch")

    # LLM analysis-prompt payload — same JSON the standalone script
    # writes to {prefix}_analysis_prompt.json.
    payload = rrg_dashboard.gen_ai_prompt(
        rrg["clean_ratio"], rrg["clean_momo"], benchmark
    )
    if cutoff is not None:
        # Same fields the standalone historical JSON carries —
        # requested_as_of_date is the requested calendar cutoff while
        # analysis_date stays the actual last valid weekly date.
        payload_obj = json.loads(payload)
        payload_obj["market_snapshot"]["requested_as_of_date"] = (
            cutoff.isoformat()
        )
        payload_obj["market_snapshot"]["historical_reconstruction"] = True
        payload = json.dumps(payload_obj, indent=2)
    with st.expander("LLM analysis prompt (JSON payload)"):
        st.json(payload)
    file_suffix = f"_{cutoff.isoformat()}" if cutoff is not None else ""
    st.download_button(
        label="Download analysis prompt (JSON)",
        data=payload,
        file_name=(
            f"{preset['prefix']}{file_suffix}_analysis_prompt.json"
            if preset is not None
            else f"RRG_Custom{file_suffix}_analysis_prompt.json"
        ),
        mime="application/json",
        key="rrg_download",
    )


def _render_fear_greed_tab(st, config: PipelineConfig) -> None:
    """Fear & Greed — headline gauge, band-shaded ``fg_score`` history
    and a sub-indicator rating heatmap over ``fear_greed_history``
    (F18-T1 — strict MVP of the user's dashboard proposal).

    All SQL / window slicing / figure construction lives in
    ``scripts/fear_greed_dashboard.py`` (imported lazily — it in turn
    lazy-imports ``plotly`` inside the figure builders, so this module
    stays importable without plotly).  Both queries — the F&G history
    and the SPY closes for the history chart's secondary-axis overlay
    (F19-T1) — go through :func:`cached_fetch_dataframe` like every
    other tab; the window preset slices the fetched frames post-query
    in pandas via ``filter_window`` / a date-bounds slice.  A failed or
    empty SPY fetch degrades to a caption — it never breaks the tab.
    """
    import fear_greed_dashboard

    with st.expander("Parameters", expanded=True):
        presets = list(fear_greed_dashboard.WINDOW_PRESETS)
        window = st.radio(
            "Window",
            options=presets,
            index=presets.index(fear_greed_dashboard.DEFAULT_WINDOW),
            horizontal=True,
            key="fg_window",
        )
        if st.button("Refresh data", key="fg_refresh"):
            _get_cached_fetch(st).clear()

    df = cached_fetch_dataframe(
        st, fear_greed_dashboard.build_fear_greed_sql(), config
    )
    if df is None:
        st.error(
            "Could not fetch report data — the Flight server is "
            "unreachable and the direct read-only DuckDB fallback "
            "failed (the database write lock is probably held by "
            "another process, or the database file is unavailable)."
        )
        return
    if df.empty:
        st.error(
            "No fear_greed_history data returned — the table is empty "
            "or has not been loaded yet (run the fear_greed_refresh "
            "Flight action or scripts/refresh_fear_greed.py)."
        )
        return

    df = fear_greed_dashboard.normalize_dates(df)

    # Second fetch — SPY closes from the earliest F&G date onward, so
    # the frame covers the "Max" window and every preset can slice it
    # post-query (fetched BEFORE the window slice below).  A failed or
    # empty SPY fetch degrades to a caption near the history chart.
    spy_df = cached_fetch_dataframe(
        st,
        fear_greed_dashboard.build_spy_sql(df["date"].min()),
        config,
    )

    df = fear_greed_dashboard.filter_window(df, window)
    if df.empty:
        st.error(
            f"No fear_greed_history rows inside the {window} window — "
            "pick a wider preset."
        )
        return

    st.caption(f"{len(df)} row(s)")

    # Headline gauge — delta vs the previous trading day (the same row
    # when the window holds a single bar, i.e. delta 0).
    latest = df.iloc[-1]
    latest_score = float(latest["fg_score"])
    prev_score = (
        float(df.iloc[-2]["fg_score"]) if len(df) >= 2 else latest_score
    )
    st.plotly_chart(
        fear_greed_dashboard.build_gauge_figure(
            latest_score, prev_score, latest["fg_rating"]
        ),
        width="stretch",
    )

    # Change caption — 1d/5d/21d deltas, each only shown when the
    # windowed history is long enough to contain that lookback.
    parts = [f"As of {latest['date'].date()}"]
    if len(df) >= 2:
        parts.append(f"1d {latest_score - prev_score:+.1f}")
    if len(df) >= 6:
        parts.append(
            f"5d {latest_score - float(df.iloc[-6]['fg_score']):+.1f}"
        )
    if len(df) >= 22:
        parts.append(
            f"21d {latest_score - float(df.iloc[-22]['fg_score']):+.1f}"
        )
    st.caption(" · ".join(parts))

    show_ma = st.checkbox("Show MA20/MA50", value=False, key="fg_ma")
    overlay_spy = st.checkbox(
        "Overlay SPY price", value=True, key="fg_spy"
    )
    spy_window = None
    if (
        spy_df is None
        or spy_df.empty
        or not {"Date", "Close"} <= set(spy_df.columns)
    ):
        st.caption(
            "SPY overlay unavailable — no SPY daily_close rows "
            "returned for the Fear & Greed date range."
        )
    elif overlay_spy:
        # Window-slice SPY to the history chart's window (the fetch
        # covered the full F&G range).  ``Date`` arrives object-dtype
        # via Flight — normalize before the bounds comparison.
        spy_window = spy_df.copy()
        spy_window["Date"] = pd.to_datetime(spy_window["Date"])
        spy_window = spy_window[
            (spy_window["Date"] >= df["date"].min())
            & (spy_window["Date"] <= df["date"].max())
        ]
    st.plotly_chart(
        fear_greed_dashboard.build_history_figure(
            df, show_ma, spy_df=spy_window
        ),
        width="stretch",
    )
    st.plotly_chart(
        fear_greed_dashboard.build_heatmap_figure(df), width="stretch"
    )
    with st.expander("Interpretation guide"):
        st.markdown(fear_greed_dashboard.FEAR_GREED_GUIDE)


def _render_correlation_tab(st, config: PipelineConfig) -> None:
    """Correlation — the multi-asset correlation dashboard over
    ``daily_close`` (F22-T1 — the five panels of
    ``docs/enhancements/20260922a.md``).

    All SQL / wide-frame shaping / figure construction lives in
    ``scripts/correlation_dashboard.py`` (imported lazily — it in turn
    lazy-imports ``plotly`` inside the figure builders, so this module
    stays importable without plotly).  The single
    (Date, Ticker, Close) query goes through
    :func:`cached_fetch_dataframe` like every other tab; the fetched
    frame is pivoted to a Date x display-label wide frame and
    ``dropna`` inner-aligned (CL=F trades on equity-market holidays),
    then window-sliced post-query in pandas via ``filter_window``.

    The long frame is filtered to the SELECTED tickers before
    coverage/alignment (F23-T2 — challenger n1): ``to_wide``'s
    ``dropna`` inner-aligns over every column it is given, so
    aligning over all five fetched series would let a DESELECTED
    short-history ticker silently collapse the window.  A configured
    asset whose column is absent from the wide frame
    (e.g. ``^TNX`` not yet loaded) is dropped with a visible
    ``st.warning`` naming the missing labels — the survivors still
    render, never a crash.  A second ``st.warning`` fires when the
    selected series' pre-alignment coverage differs (per
    :func:`correlation_dashboard.series_coverage` on the
    selected-only long frame), naming the limiting series and its
    range.  The "Returns basis"
    radio (Daily | Log returns) drives the right-hand heatmap, the
    rolling chart and the scatter; the left heatmap is always Levels.
    Sections with fewer than two usable aligned rows render
    ``st.info`` instead of a figure — the guide expanders still render.

    Guides (F27-T1 — "integrate but not replace"): a collapsed
    ``st.expander("About these relationships")`` right after the
    Parameters block renders ``corr_dash.CORR_INTRO_GUIDE`` — the
    five-asset legend and the why-these-relationships-matter context
    from ``docs/enhancements/20260923 correlation dashboard info.md``.
    Each of the five chart sections is still followed by ONE
    ``st.expander("How to read this chart")``, now rendering two
    layers: the pre-existing ``corr_dash.CORR_GUIDE[key]`` mechanics
    text first (byte-identical), then a bold separator heading, then
    ``corr_dash.CORR_LOOKFOR_GUIDE[key]`` — the doc's "what to look
    for" item for that chart.
    """
    import correlation_dashboard as corr_dash

    all_labels = list(corr_dash.CORR_TICKERS.values())
    pair_options = [
        corr_dash.pair_label(p) for p in corr_dash.DEFAULT_ROLLING_PAIRS
    ]

    with st.expander("Parameters", expanded=True):
        presets = list(corr_dash.WINDOW_PRESETS)
        window = st.radio(
            "Window",
            options=presets,
            index=presets.index(corr_dash.DEFAULT_WINDOW),
            horizontal=True,
            key="corr_window",
        )
        roll_window = st.number_input(
            "Rolling window (trading days)",
            min_value=corr_dash.ROLLING_WINDOW_MIN,
            max_value=corr_dash.ROLLING_WINDOW_MAX,
            value=corr_dash.DEFAULT_ROLLING_WINDOW,
            step=1,
            key="corr_rollwin",
        )
        ret_basis = st.radio(
            "Returns basis",
            options=list(corr_dash.RET_BASIS_OPTIONS),
            index=list(corr_dash.RET_BASIS_OPTIONS).index(
                corr_dash.DEFAULT_RET_BASIS
            ),
            horizontal=True,
            key="corr_retbasis",
        )
        assets = st.multiselect(
            "Assets",
            options=all_labels,
            default=all_labels,
            key="corr_assets",
        )
        selected_pair_labels = st.multiselect(
            "Rolling-correlation pairs",
            options=pair_options,
            default=pair_options,
            key="corr_pairs",
        )
        scatter_x = st.selectbox(
            "Scatter X",
            options=all_labels,
            index=all_labels.index("WTI") if "WTI" in all_labels else 0,
            key="corr_scatter_x",
        )
        scatter_y = st.selectbox(
            "Scatter Y",
            options=all_labels,
            index=(
                all_labels.index("TNX_10Y")
                if "TNX_10Y" in all_labels
                else 0
            ),
            key="corr_scatter_y",
        )
        if st.button("Refresh data", key="corr_refresh"):
            _get_cached_fetch(st).clear()

    # Tab-level intro guide (F27-T1) — the cross-asset "why these
    # relationships matter" context from the second source doc,
    # collapsed by default like every other guide expander.  Placed
    # after Parameters and before the first chart section.
    with st.expander("About these relationships"):
        st.markdown(corr_dash.CORR_INTRO_GUIDE)

    # Min-2-assets guard — a correlation matrix needs at least two
    # series; warn and bail before hitting the database.
    if len(assets) < 2:
        st.warning(
            "Select at least two assets — a correlation needs a pair."
        )
        return

    df = cached_fetch_dataframe(st, corr_dash.build_corr_sql(), config)
    if df is None:
        st.error(
            "Could not fetch report data — the Flight server is "
            "unreachable and the direct read-only DuckDB fallback "
            "failed (the database write lock is probably held by "
            "another process, or the database file is unavailable)."
        )
        return
    if df.empty:
        st.error(
            "No daily_close data returned for the correlation tickers "
            "(^TNX, CL=F, ^IRX, SPY, SMH) — the table is empty or the "
            "macro series have not been loaded yet."
        )
        return

    # Restrict the long frame to the SELECTED tickers BEFORE the
    # coverage check and to_wide's dropna inner-alignment (F23-T2 —
    # challenger n1): aligning over every fetched series would let a
    # deselected short-history ticker collapse the aligned window
    # anyway, and the coverage warning would name series that are not
    # even plotted.  Labels map back to raw tickers via the inverse of
    # CORR_TICKERS; an unknown label simply contributes no ticker and
    # is reported by the missing-column warning below.
    label_to_ticker = {l: t for t, l in corr_dash.CORR_TICKERS.items()}
    selected_raw = [
        label_to_ticker[l] for l in assets if l in label_to_ticker
    ]
    df = df[df["Ticker"].isin(selected_raw)]

    # Coverage check BEFORE to_wide's dropna inner-alignment: if the
    # selected series do not share the same (first, last) valid range,
    # warn and name the limiting (shortest-span) series — the aligned
    # window is silently shortened to its coverage otherwise.
    coverage = corr_dash.series_coverage(df)
    sel_cov = {l: r for l, r in coverage.items() if l in assets}
    if len(set(sel_cov.values())) > 1:
        limit_label, (cov_first, cov_last) = min(
            sel_cov.items(), key=lambda kv: kv[1][1] - kv[1][0]
        )
        st.warning(
            f"{limit_label} only covers "
            f"{cov_first:%Y-%m-%d} → {cov_last:%Y-%m-%d} — "
            "aligned window shortened."
        )

    wide = corr_dash.to_wide(df)

    # Drop configured-but-absent series with a visible warning (a
    # ticker that has not been backfilled yet must not crash the tab).
    missing_selected = [l for l in assets if l not in wide.columns]
    if missing_selected:
        st.warning(
            "No daily_close rows for: "
            + ", ".join(missing_selected)
            + " — excluded from every chart (run a backfill to load "
            "them)."
        )
    selected = [l for l in assets if l in wide.columns]
    if len(selected) < 2:
        st.warning(
            "Fewer than two selected assets have data — nothing to "
            "correlate yet."
        )
        return
    wide = wide[selected]

    wide = corr_dash.filter_window(wide, window)
    if wide.empty:
        st.error(
            f"No aligned correlation rows inside the {window} window "
            "— pick a wider preset."
        )
        return

    st.caption(
        f"{len(wide)} aligned trading day(s) · {len(selected)} series"
    )
    ret_kind = corr_dash.RET_BASIS_TO_KIND.get(ret_basis, "daily")

    def _guide(key: str) -> None:
        # Two layers inside ONE expander (F27-T1): the CORR_GUIDE
        # mechanics text first (byte-identical), then the asset-guide
        # "what to look for" entry under a bold separator heading.
        with st.expander("How to read this chart"):
            st.markdown(corr_dash.CORR_GUIDE[key])
            st.markdown("**What to look for — the asset-guide view.**")
            st.markdown(corr_dash.CORR_LOOKFOR_GUIDE[key])

    # 1) Heatmaps — levels (left, always) vs the chosen returns basis
    # (right).  None -> insufficient aligned rows -> st.info.
    heatmaps = corr_dash.build_heatmap_figures(wide, ret_kind)
    if heatmaps is None:
        st.info(
            "Insufficient aligned data for the correlation heatmaps "
            "— need at least two aligned rows."
        )
    else:
        levels_fig, returns_fig = heatmaps
        col_levels, col_returns = st.columns(2)
        with col_levels:
            st.plotly_chart(levels_fig, width="stretch")
        with col_returns:
            st.plotly_chart(returns_fig, width="stretch")
    _guide("heatmap")

    # 2) Normalized base=100 overlay.
    st.plotly_chart(
        corr_dash.build_normalized_figure(wide), width="stretch"
    )
    _guide("normalized")

    # 3) Multi-panel overlay (dual-axis rows + shared-% row).
    st.plotly_chart(
        corr_dash.build_multipanel_figure(wide), width="stretch"
    )
    _guide("multipanel")

    # 4) Rolling correlations of the chosen returns basis for the
    # chosen pairs.  The effective window is clamped to the available
    # returns history — caption it when the clamp engaged.
    pairs = [
        corr_dash.parse_pair_label(text)
        for text in selected_pair_labels
    ]
    pairs = [
        (a, b)
        for a, b in pairs
        if a in wide.columns and b in wide.columns
    ]
    if pairs:
        rolling_fig, effective_window = corr_dash.build_rolling_figure(
            wide, roll_window, pairs, ret_kind
        )
        if effective_window < int(roll_window):
            st.caption(
                f"Rolling window clamped to {effective_window} "
                f"trading days — only {len(wide)} aligned rows in "
                "the selected window."
            )
        st.plotly_chart(rolling_fig, width="stretch")
    else:
        st.info(
            "No rolling-correlation pairs selected with data — pick "
            "at least one pair."
        )
    _guide("rolling")

    # 5) Scatter + OLS trendline for the chosen pair on the chosen
    # returns basis.  None -> insufficient aligned rows -> st.info.
    if scatter_x in wide.columns and scatter_y in wide.columns:
        scatter_fig = corr_dash.build_scatter_figure(
            wide, scatter_x, scatter_y, ret_kind
        )
        if scatter_fig is None:
            st.info(
                "Insufficient aligned data for the scatter — need "
                "at least two aligned rows for the pair."
            )
        else:
            st.plotly_chart(scatter_fig, width="stretch")
    else:
        st.info(
            "The selected scatter pair is not both loaded — pick two "
            "series with data."
        )
    _guide("scatter")

    # Data table + CSV download of the windowed wide frame.
    with st.expander("Data table (aligned window)"):
        st.dataframe(wide, width="stretch")
        st.download_button(
            label="Download as CSV",
            data=wide.to_csv().encode("utf-8"),
            file_name="correlation_window.csv",
            mime="text/csv",
            key="corr_download",
        )


# ------------------------------------------------------------------
# Deep Dive fundamentals panel (LC-T9) — best-effort, below the chart.
# The chart is primary: this renderer never raises and never stops the
# app; every failure state degrades to a single info/warning line.
# ------------------------------------------------------------------

_FUNDAMENTAL_FACTOR_LABELS = (
    ("growth", "Growth"),
    ("profitability", "Profitability"),
    ("cash_generation", "Cash Generation"),
    ("balance_sheet", "Balance Sheet"),
    ("shareholder_quality", "Shareholder Quality"),
    ("stability", "Stability"),
)

_FUNDAMENTAL_METRIC_LABELS = (
    ("pe_ttm", "P/E (TTM)"),
    ("ev_ebitda", "EV/EBITDA"),
    ("ev_sales", "EV/Sales"),
    ("p_fcf", "P/FCF"),
    ("fcf_yield", "FCF yield"),
    ("peg", "PEG"),
)


def _fundamentals_section(profile, name):
    """Return ``profile[name]`` when it is a dict, else ``{}``."""
    section = profile.get(name) if isinstance(profile, dict) else None
    return section if isinstance(section, dict) else {}


def _fundamentals_text(value, fallback="N/A"):
    if isinstance(value, str) and value.strip():
        return value.strip()
    return fallback


def _fundamentals_number(value):
    """``g``-format a metric value; ``N/A`` for null/non-numeric."""
    if value is None or isinstance(value, bool):
        return "N/A"
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return "N/A"
    if not math.isfinite(number):
        return "N/A"
    return f"{number:g}"


def _fundamentals_coverage(value):
    """Valuation coverage is a 0–1 fraction; render it as a percent."""
    if value is None or isinstance(value, bool):
        return "N/A"
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return "N/A"
    if not math.isfinite(number):
        return "N/A"
    if 0.0 <= number <= 1.0:
        return f"{number * 100:.1f}%"
    return f"{number:.1f}%"


def _fundamentals_reliability(value):
    return value.strip().upper() if isinstance(value, str) else ""


def _render_deep_dive_fundamentals(st, symbol, config, fetch_fn, metadata_fn=None) -> None:
    """Render the best-effort fundamentals panel for ``symbol``.

    ``fetch_fn(ticker)`` returns an LC-T8 ``FetchResult`` and
    ``metadata_fn(ticker)`` (optional) returns a local
    ``company_metadata`` row dict or ``None`` for the non-OK fallback
    caption.  When ``config.fundamentals.enabled`` is false nothing is
    rendered and ``fetch_fn`` is never called.  This renderer never
    raises: a raising ``fetch_fn``/``metadata_fn``, a malformed
    profile, and every non-OK status degrade to ``N/A`` lines or a
    single info/warning line.  ``null`` always renders as ``N/A``,
    never 0.
    """
    import deep_dive_fundamentals as _fund

    fundamentals_cfg = getattr(config, "fundamentals", None)
    if fundamentals_cfg is not None and not getattr(
        fundamentals_cfg, "enabled", True
    ):
        return
    base_url = (
        getattr(fundamentals_cfg, "base_url", "") or _fund.DEFAULT_BASE_URL
    )

    try:
        result = fetch_fn(symbol)
    except Exception:
        result = _fund.FetchResult(
            _fund.BAD_DATA, detail="fundamentals fetch raised"
        )
    status = getattr(result, "status", None)
    profile = getattr(result, "profile", None)
    if not isinstance(profile, dict):
        profile = {}

    if status != _fund.OK:
        row = None
        if metadata_fn is not None:
            try:
                row = metadata_fn(symbol)
            except Exception:
                row = None
        if isinstance(row, dict) and row:
            st.caption(
                "Local metadata: "
                + " · ".join(
                    _fundamentals_text(row.get(key))
                    for key in (
                        "company_name",
                        "sector",
                        "industry",
                        "quote_type",
                    )
                )
            )
        if status == _fund.NOT_FOUND:
            st.info(f"No fundamental ranking for {symbol}")
        elif status == _fund.UNAVAILABLE:
            st.warning(
                "Fundamentals: fundamentals snapshot rebuild in "
                "progress — retry later."
            )
        elif status == _fund.UNREACHABLE:
            st.warning(
                f"Fundamentals: fundamentals service unreachable at {base_url}."
            )
        elif status == _fund.UNSUPPORTED:
            st.info(f"Fundamentals: fundamentals API does not cover {symbol}.")
        else:
            st.warning(
                "Fundamentals: fundamentals data unavailable "
                "(inconsistent snapshot)."
            )
        return

    try:
        quality = _fundamentals_section(profile, "quality")
        classification = _fundamentals_section(profile, "classification")
        factors = _fundamentals_section(profile, "factors")
        explanation = _fundamentals_section(profile, "explanation")
        valuation = _fundamentals_section(profile, "valuation")
        risk = _fundamentals_section(profile, "risk")
        momentum = _fundamentals_section(profile, "momentum")
        screens = _fundamentals_section(profile, "screens")

        company_name = _fundamentals_text(
            profile.get("company_name"), fallback=str(symbol)
        )
        st.markdown(f"#### Fundamentals — {company_name} ({symbol})")
        st.markdown(
            f"Quality status: {_fundamentals_text(quality.get('quality_status'))}"
            f" · Sector: {_fundamentals_text(classification.get('sector'))}"
            f" · Industry: {_fundamentals_text(classification.get('industry'))}"
            f" · Peer group: {_fundamentals_text(classification.get('peer_group'))}"
        )
        analysis_date = getattr(result, "analysis_date", None) or profile.get(
            "analysis_date"
        )
        st.caption(
            f"As of {_fundamentals_text(analysis_date)} · "
            f"{_fundamentals_text(profile.get('methodology_version'))}"
        )

        for key, words in (
            ("why_good", "**Why good:**"),
            ("why_bad", "**Why bad:**"),
        ):
            text = explanation.get(key)
            if (
                isinstance(text, str)
                and text.strip()
                and text.strip().lower() != "(none)"
            ):
                st.markdown(f"{words} {text.strip()}")

        # LC-T10: section tables side-by-side in left-to-right columns
        # instead of stacked markdown bullets.  Row 1: Factors |
        # Quality cohorts | Valuation.  Row 2: Risk | Reasons.
        (
            col_factors,
            col_quality,
            col_valuation,
        ) = st.columns(3)

        with col_factors:
            st.markdown("**Factors**")
            st.table(
                [
                    {
                        "Factor": factor_label,
                        "Score": _fund.format_percentile(
                            factors.get(factor_key)
                        ),
                    }
                    for factor_key, factor_label in _FUNDAMENTAL_FACTOR_LABELS
                ]
            )

        with col_quality:
            st.markdown("**Quality cohorts**")
            quality_rows = [
                {
                    "Cohort": "Overall",
                    "Percentile": _fund.format_percentile(
                        quality.get("overall_percentile")
                    ),
                    "Rank": "N/A",
                    "Reliability": "N/A",
                }
            ]
            for label, prefix in (
                ("Sector", "sector"),
                ("Industry", "industry"),
                ("Peer group", "peer"),
            ):
                reliability = _fundamentals_reliability(
                    classification.get(f"{prefix}_benchmark_reliability")
                )
                if reliability == "INVALID":
                    quality_rows.append(
                        {
                            "Cohort": label,
                            "Percentile": "N/A",
                            "Rank": "N/A",
                            "Reliability": "INVALID",
                        }
                    )
                    continue
                quality_rows.append(
                    {
                        "Cohort": label,
                        "Percentile": _fund.format_percentile(
                            quality.get(f"{prefix}_percentile")
                        ),
                        "Rank": _fund.format_rank(
                            quality.get(f"{prefix}_rank"),
                            quality.get(f"{prefix}_rank_n"),
                        ),
                        "Reliability": reliability or "N/A",
                    }
                )
                if reliability == "LOW":
                    st.caption(
                        f"{label} cohort reliability is LOW — treat the "
                        f"{label.lower()} percentile with caution."
                    )
            st.table(quality_rows)

        with col_valuation:
            st.markdown("**Valuation** (cheap percentile: higher = cheaper)")
            st.markdown(
                f"- Score: {_fund.format_percentile(valuation.get('score'))}"
                f" · Coverage: {_fundamentals_coverage(valuation.get('coverage'))}"
                f" · Status: {_fundamentals_text(valuation.get('status'))}"
            )
            st.markdown(
                f"- Market cap: {_fund.format_money(valuation.get('market_cap'))}"
                f" · Enterprise value: {_fund.format_money(valuation.get('enterprise_value'))}"
            )
            metrics = valuation.get("metrics")
            if not isinstance(metrics, dict):
                metrics = {}
            valuation_rows = []
            for metric_key, metric_label in _FUNDAMENTAL_METRIC_LABELS:
                entry = metrics.get(metric_key)
                if not isinstance(entry, dict):
                    entry = {}
                reliability = _fundamentals_reliability(
                    entry.get("reliability")
                )
                cheap = (
                    "N/A"
                    if reliability == "INVALID"
                    else _fund.format_percentile(
                        entry.get("cheap_percentile")
                    )
                )
                valuation_rows.append(
                    {
                        "Metric": metric_label,
                        "Value": _fundamentals_number(entry.get("value")),
                        "Cheap % (higher=cheaper)": cheap,
                        "Reliability": reliability or "N/A",
                    }
                )
            st.table(valuation_rows)

        col_risk, col_reasons = st.columns([1, 2])

        with col_risk:
            st.markdown("**Risk**")
            flag_values = {}
            for flag_key, flag_label_text in (
                ("positive_flags", "Positive flags"),
                ("red_flags", "Red flags"),
            ):
                flags = risk.get(flag_key)
                if isinstance(flags, list):
                    flags_text = (
                        ", ".join(_fund.flag_label(flag) for flag in flags)
                        or "none"
                    )
                else:
                    flags_text = "N/A"
                flag_values[flag_label_text] = flags_text
            st.table(
                [
                    {
                        "Item": "Risk status",
                        "Value": _fundamentals_text(
                            risk.get("risk_status")
                        ),
                    },
                    {
                        "Item": "Data quality score",
                        "Value": _fund.format_percentile(
                            risk.get("data_quality_score")
                        ),
                    },
                    {
                        "Item": "Positive flags",
                        "Value": flag_values["Positive flags"],
                    },
                    {
                        "Item": "Red flags",
                        "Value": flag_values["Red flags"],
                    },
                ]
            )

        with col_reasons:
            st.markdown("**Reasons**")
            reasons = profile.get("reasons")
            reason_rows = []
            if isinstance(reasons, list):
                for reason in reasons:
                    if not isinstance(reason, dict):
                        continue
                    kind = reason.get("kind")
                    kind_text = (
                        kind.strip().lower()
                        if isinstance(kind, str) and kind.strip()
                        else "neutral"
                    )
                    text = reason.get("text")
                    if not (isinstance(text, str) and text.strip()):
                        text = _fund.flag_label(reason.get("code"))
                    reason_rows.append(
                        {"Kind": kind_text, "Reason": text.strip()}
                    )
            if not reason_rows:
                reason_rows = [{"Kind": "N/A", "Reason": "N/A"}]
            st.table(reason_rows)

        matches = screens.get("matches")
        if isinstance(matches, list):
            matches_text = (
                ", ".join(str(match) for match in matches if str(match).strip())
                or "none"
            )
        else:
            matches_text = "N/A"
        st.markdown(f"- Screens matches: {matches_text}")

        st.caption(
            f"Momentum: trend {_fundamentals_text(momentum.get('quality_trend'))}"
            f" · quadrant {_fundamentals_text(momentum.get('quadrant'))}"
        )
    except Exception:
        try:
            st.info(
                "Fundamentals: fundamentals data unavailable "
                "(inconsistent snapshot)."
            )
        except Exception:
            pass


def _render_deep_dive_tab(st, config: PipelineConfig) -> None:
    """Deep Dive — interactive Lightweight Charts candlestick explorer.

    Chart-first layout: the chart owns the main area (the slot is
    reserved via ``st.container`` *before* the controls) and every
    control lives inside a collapsed ``st.expander`` so widgets never
    dominate the view.

    All data/indicator logic is delegated to :mod:`src.deep_dive`
    (LC-T1 — injection-safe OHLCV SQL over ``daily_close``, load /
    normalize, vectorized WMA / PPO / Bollinger / ATR, payload
    serialization) and rendering goes through the project-owned static
    component ``scripts/lightweight_deep_dive`` (LC-T2) — candlesticks
    only, fixed light theme, desktop-appropriate height.  The symbol
    universe comes from ``config.ingestion.tickers``; data is fetched
    through the shared :func:`cached_fetch_dataframe` Flight-first /
    read-only-DuckDB path like every other tab — no writable DuckDB
    connection is ever opened here.  A failed fetch surfaces as
    ``st.error`` and an empty result as ``st.info``, never exceptions.
    """
    from datetime import date as _date, timedelta as _timedelta

    from src import deep_dive
    import lightweight_deep_dive

    tickers = list(config.ingestion.tickers or [])
    if not tickers:
        st.warning(
            "No tickers are configured (ingestion.tickers is empty) — "
            "add symbols to src/config.yaml to use the Deep Dive tab."
        )
        return

    # Restore persisted control prefs BEFORE any widget is created —
    # each key is seeded into session_state only when absent so the
    # user's current in-session choices always win (LC-T5).  Corrupt or
    # wrong-typed values are dropped back to the widget defaults.
    for _pref_key, _pref_value in _load_deep_dive_prefs().items():
        if _pref_key in st.session_state:
            continue
        if _pref_key in ("dd_start", "dd_end"):
            try:
                _pref_value = _date.fromisoformat(str(_pref_value))
            except ValueError:
                continue
        elif _pref_key == "dd_timeframe":
            if _pref_value not in deep_dive.TIMEFRAMES:
                continue
        elif _pref_key in ("dd_wma_fast_len", "dd_wma_slow_len"):
            if (
                isinstance(_pref_value, bool)
                or not isinstance(_pref_value, (int, float))
                or not float(_pref_value).is_integer()
                or not 1 <= _pref_value <= 500
            ):
                continue
            _pref_value = int(_pref_value)
        else:  # checkbox flags must be real bools
            if not isinstance(_pref_value, bool):
                continue
        st.session_state[_pref_key] = _pref_value

    # Chart-first: declare the chart slot BEFORE the controls so the
    # chart renders above the collapsed expander on the page.
    chart_slot = st.container()

    with st.expander("Deep Dive controls", expanded=False):
        col_sym, col_dates, col_wma = st.columns(3)
        with col_sym:
            # A ticker pushed in from the Predefined Scan tab may sit
            # outside the configured universe — offer it as an extra
            # option so the hand-off never silently snaps back.
            symbol_options = list(tickers)
            _pushed = st.session_state.get("dd_symbol")
            if isinstance(_pushed, str) and _pushed not in symbol_options:
                symbol_options.append(_pushed)
            symbol = st.selectbox(
                "Symbol", options=symbol_options, index=0, key="dd_symbol"
            )
            timeframe = st.selectbox(
                "Timeframe",
                options=list(deep_dive.TIMEFRAMES),
                index=0,  # "daily" default
                key="dd_timeframe",
            )
        with col_dates:
            # Defaults: the latest 3 years where possible
            # (DEFAULT_LOOKBACK_YEARS).
            end_default = _date.today()
            start_default = end_default - _timedelta(
                days=365 * deep_dive.DEFAULT_LOOKBACK_YEARS
            )
            start_date = st.date_input(
                "Start date", value=start_default, key="dd_start"
            )
            end_date = st.date_input(
                "End date", value=end_default, key="dd_end"
            )
        with col_wma:
            wma_fast_len = st.number_input(
                "WMA fast length",
                min_value=1,
                max_value=500,
                value=deep_dive.DEFAULT_WMA_FAST,  # 4
                step=1,
                key="dd_wma_fast_len",
            )
            wma_slow_len = st.number_input(
                "WMA slow length",
                min_value=1,
                max_value=500,
                value=deep_dive.DEFAULT_WMA_SLOW,  # 14
                step=1,
                key="dd_wma_slow_len",
            )
        # Eight independent indicator toggles (payload echo keys match
        # src.deep_dive.TOGGLE_KEYS).
        tcol1, tcol2, tcol3, tcol4 = st.columns(4)
        with tcol1:
            show_wma_fast = st.checkbox(
                "WMA fast", value=True, key="dd_show_wma_fast"
            )
            show_ppo = st.checkbox("PPO", value=False, key="dd_show_ppo")
        with tcol2:
            show_wma_slow = st.checkbox(
                "WMA slow", value=True, key="dd_show_wma_slow"
            )
            show_bollinger = st.checkbox(
                "Bollinger bands", value=False, key="dd_show_bollinger"
            )
        with tcol3:
            show_volume_profile = st.checkbox(
                "Volume profile",
                value=True,
                key="dd_show_volume_profile",
            )
            show_atr = st.checkbox("ATR", value=False, key="dd_show_atr")
        with tcol4:
            show_willr = st.checkbox(
                "Williams %R", value=False, key="dd_show_willr"
            )
            show_stoch = st.checkbox(
                "Slow Stochastic", value=False, key="dd_show_stoch"
            )
            show_fundamentals = st.checkbox(
                "Fundamentals", value=True, key="dd_show_fundamentals"
            )
        if st.button("Refresh data", key="dd_refresh"):
            _get_cached_fetch(st).clear()

    # Fundamentals slot declared AFTER the controls expander so the
    # visual order is chart -> Deep Dive controls -> Fundamentals
    # (LC-T10 position swap; chart_slot above stays declared first).
    fundamentals_slot = st.container()

    toggles = {
        "wma_fast": bool(show_wma_fast),
        "wma_slow": bool(show_wma_slow),
        "ppo": bool(show_ppo),
        "bollinger": bool(show_bollinger),
        "atr": bool(show_atr),
        "volume_profile": bool(show_volume_profile),
        "willr": bool(show_willr),
        "stoch": bool(show_stoch),
    }

    # Persist the current control values (everything except the symbol)
    # so they survive ticker switches and full app restarts (LC-T5).
    # Dates serialize as YYYY-MM-DD strings; all IO errors are swallowed.
    _save_deep_dive_prefs(
        {
            "dd_timeframe": timeframe,
            "dd_start": start_date.isoformat()
            if hasattr(start_date, "isoformat")
            else str(start_date),
            "dd_end": end_date.isoformat()
            if hasattr(end_date, "isoformat")
            else str(end_date),
            "dd_wma_fast_len": wma_fast_len,
            "dd_wma_slow_len": wma_slow_len,
            "dd_show_wma_fast": bool(show_wma_fast),
            "dd_show_wma_slow": bool(show_wma_slow),
            "dd_show_ppo": bool(show_ppo),
            "dd_show_bollinger": bool(show_bollinger),
            "dd_show_atr": bool(show_atr),
            "dd_show_volume_profile": bool(show_volume_profile),
            "dd_show_willr": bool(show_willr),
            "dd_show_stoch": bool(show_stoch),
            "dd_show_fundamentals": bool(show_fundamentals),
        }
    )

    # cached_fetch_dataframe returns None when BOTH the Flight path and
    # the read-only DuckDB fallback failed — record that distinctly
    # from an empty result so the UI errors rather than "no data".
    fetch_state = {"failed": False}

    def _fetch(sql: str):
        frame = cached_fetch_dataframe(st, sql, config)
        if frame is None:
            fetch_state["failed"] = True
        return frame

    with chart_slot:
        try:
            ohlcv = deep_dive.load_ohlcv(
                symbol,
                timeframe,
                start_date,
                end_date,
                fetch_fn=_fetch,
            )
        except ValueError as exc:
            st.error(f"Invalid Deep Dive parameters: {exc}")
            return

        if fetch_state["failed"]:
            st.error(
                "Could not fetch Deep Dive data — the Flight server "
                "is unreachable and the direct read-only DuckDB "
                "fallback failed (the database write lock is "
                "probably held by another process, or the database "
                "file is unavailable)."
            )
            return
        if ohlcv.empty:
            st.info(
                f"No daily_close data for {symbol} between "
                f"{start_date} and {end_date} — widen the date "
                "range or pick another symbol."
            )
            return

        try:
            frame = deep_dive.add_indicators(
                ohlcv,
                wma_fast=wma_fast_len,
                wma_slow=wma_slow_len,
            )
            payload = deep_dive.build_chart_payload(
                frame, symbol, timeframe, toggles
            )
        except ValueError as exc:
            st.error(f"Invalid Deep Dive parameters: {exc}")
            return

        meta = payload["meta"]
        st.caption(
            f"{meta['symbol']} · {meta['timeframe']} · "
            f"{meta['bar_count']} bars · adjusted OHLC"
        )
        lightweight_deep_dive.render_deep_dive_chart(
            payload,
            height=_DEEP_DIVE_CHART_HEIGHT,
            key="dd_chart",
        )

    if show_fundamentals:
        with fundamentals_slot:
            _render_deep_dive_fundamentals(
                st,
                symbol,
                config,
                _production_fundamentals_fetch_fn(st, config),
                _production_fundamentals_metadata_fn(st, config),
            )


def main() -> None:
    """Streamlit entrypoint — run via ``streamlit run scripts/report_app.py``."""
    import streamlit as st

    st.set_page_config(page_title="Market Dashboard", layout="wide")
    st.title("Market Dashboard")

    try:
        config = PipelineConfig.from_yaml(_CONFIG_PATH)
    except Exception as exc:
        st.error(f"Failed to load configuration ({_CONFIG_PATH}): {exc}")
        return

    (
        tab_volume_accel,
        tab_daily_volume,
        tab_predefined_scan,
        tab_top25,
        tab_accel,
        tab_breadth,
        tab_rrg,
        tab_fear_greed,
        tab_correlation,
        tab_deep_dive,
    ) = st.tabs(
        [
            "Weekly Volume Acceleration/Deceleration",
            "Daily Volume Acceleration/Deceleration",
            "Predefined Scan",
            "Daily — Top 25 by Dollar Volume",
            "Daily — Acceleration Candidates",
            "Market Breadth",
            "Relative Rotation (RRG)",
            "Fear & Greed",
            "Correlation",
            "Deep Dive",
        ]
    )
    with tab_volume_accel:
        _render_weekly_combined_enhanced_tab(st, config)
    with tab_daily_volume:
        _render_daily_combined_enhanced_tab(st, config)
    with tab_predefined_scan:
        _render_predefined_scan_tab(st, config)
    with tab_top25:
        _render_top25_tab(st, config)
    with tab_accel:
        _render_accel_tab(st, config)
    with tab_breadth:
        _render_market_breadth_tab(st, config)
    with tab_rrg:
        _render_rrg_tab(st, config)
    with tab_fear_greed:
        _render_fear_greed_tab(st, config)
    with tab_correlation:
        _render_correlation_tab(st, config)
    with tab_deep_dive:
        _render_deep_dive_tab(st, config)


# ``streamlit run`` executes this file as __main__, while unit tests
# import it as a plain module — the guard keeps imports side-effect
# free (no widgets rendered, no data fetched during test collection).
if __name__ == "__main__":
    main()
