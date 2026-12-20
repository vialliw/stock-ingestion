"""Edge analysis: forward performance of weekly "Strong Acceleration"
signals (the Weekly Volume Acceleration/Deceleration tab's top regime).

Replays the report's own logic over every historical week in one pass:

* weekly bars use the report's ``DATE_TRUNC('week')`` Monday-start
  bucketing and ``arg_max`` last-close convention;
* ``rvol = week_volume / AVG(trailing 30 weeks, current included)`` —
  identical to ``_weekly_cte_prefix`` (``week_rank <= lookback``
  includes the current week);
* ``dollar_rank`` orders all tickers within the week by dollar volume
  — identical to the report's ranked CTE — and the signal requires
  ``dollar_rank <= 50`` (default top_k) plus ``rvol >= 2.5``
  (default strong_accel).

Forward returns are close-to-close over the next 1-4 weekly bars.
Baselines: the same-week top-50 universe and SPY.

Run:  python scripts/analyze_strong_accel_edge.py [--min-history 30]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

from report_app import fetch_dataframe  # noqa: E402
from src.config import PipelineConfig  # noqa: E402

_CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"

_TOP_K = 50
_STRONG_ACCEL = 2.5
_LOOKBACK = 30

# One query: weekly bars + trailing averages + dollar rank + forward
# closes for every (ticker, week) — mirrors the report CTEs exactly.
_PANEL_SQL = """
WITH daily_base AS (
  SELECT
    Ticker,
    Date,
    "Close",
    Volume,
    ((Open + High + Low + "Close") / 4.0) * Volume AS trade_money
  FROM daily_close
),
weekly_bars AS (
  SELECT
    Ticker,
    DATE_TRUNC('week', Date) AS week_start,
    arg_max("Close", Date) AS week_close,
    SUM(Volume) AS week_volume,
    SUM(trade_money) AS week_trade_money
  FROM daily_base
  GROUP BY 1, 2
),
metrics AS (
  SELECT
    Ticker,
    week_start,
    week_close,
    week_volume,
    week_trade_money,
    AVG(week_volume) OVER (
      PARTITION BY Ticker ORDER BY week_start
      ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
    ) AS avg_volume,
    COUNT(*) OVER (
      PARTITION BY Ticker ORDER BY week_start
      ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
    ) AS n_hist,
    LEAD(week_close, 1) OVER (PARTITION BY Ticker ORDER BY week_start) AS fwd1,
    LEAD(week_close, 2) OVER (PARTITION BY Ticker ORDER BY week_start) AS fwd2,
    LEAD(week_close, 3) OVER (PARTITION BY Ticker ORDER BY week_start) AS fwd3,
    LEAD(week_close, 4) OVER (PARTITION BY Ticker ORDER BY week_start) AS fwd4
  FROM weekly_bars
),
ranked AS (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY week_start ORDER BY week_trade_money DESC
    ) AS dollar_rank
  FROM metrics
)
SELECT
  week_start,
  Ticker,
  week_close,
  week_volume * 1.0 / NULLIF(avg_volume, 0) AS rvol,
  dollar_rank,
  n_hist,
  fwd1,
  fwd2,
  fwd3,
  fwd4
FROM ranked
ORDER BY week_start, dollar_rank
"""


def _summarize(name, rets: pd.Series, spy: pd.Series | None = None):
    n = len(rets)
    if n == 0:
        return {"cohort": name, "n": 0}
    mean = rets.mean()
    out = {
        "cohort": name,
        "n": n,
        "mean %": round(mean * 100, 2),
        "median %": round(rets.median() * 100, 2),
        "win rate %": round((rets > 0).mean() * 100, 1),
        "std %": round(rets.std() * 100, 2),
        "t-stat": round(mean / (rets.std() / n**0.5), 2) if rets.std() else None,
    }
    if spy is not None:
        excess = rets - spy
        out["excess vs SPY mean %"] = round(excess.mean() * 100, 2)
        out["excess win %"] = round((excess > 0).mean() * 100, 1)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--min-history",
        type=int,
        default=_LOOKBACK,
        help="minimum prior weekly bars required (default 30)",
    )
    args = ap.parse_args()

    config = PipelineConfig.from_yaml(_CONFIG_PATH)
    df = fetch_dataframe(_PANEL_SQL, config)
    if df is None or df.empty:
        sys.exit("No data returned — Flight down and DuckDB locked?")

    df["week_start"] = pd.to_datetime(df["week_start"])
    df = df[df["n_hist"] >= args.min_history]
    # No lookahead: only weeks with all four forward bars observed are
    # meaningful for every horizon; per-horizon drops handle the rest.
    weeks = sorted(df["week_start"].unique())
    print(
        f"Panel: {len(df):,} ticker-weeks, {df['Ticker'].nunique()} tickers, "
        f"{weeks[0].date()} .. {weeks[-1].date()} ({len(weeks)} weeks)\n"
    )

    universe = df[df["dollar_rank"] <= _TOP_K].copy()
    signal = universe[universe["rvol"] >= _STRONG_ACCEL]
    spy = df[df["Ticker"] == "SPY"].set_index("week_start")

    print(
        f"Signals (Strong Acceleration, rvol>={_STRONG_ACCEL}x, "
        f"top-{_TOP_K}): {len(signal):,} ticker-weeks across "
        f"{signal['week_start'].nunique()} weeks, "
        f"{signal['Ticker'].nunique()} unique tickers "
        f"({len(signal) / max(len(universe), 1) * 100:.1f}% of universe "
        "ticker-weeks)\n"
    )

    rows = []
    for h in (1, 2, 3, 4):
        col = f"fwd{h}"
        sig = signal.dropna(subset=[col])
        uni = universe.dropna(subset=[col])
        sig_ret = sig[col] / sig["week_close"] - 1
        uni_ret = uni[col] / uni["week_close"] - 1
        spy_for_sig = (
            sig["week_start"].map(spy[col] / spy["week_close"] - 1)
            if not spy.empty
            else None
        )
        s = _summarize("StrongAccel", sig_ret, spy_for_sig)
        s["h"] = h
        u = _summarize("Top-50 universe", uni_ret)
        u["h"] = h
        rows += [s, u]
    out = pd.DataFrame(rows).set_index(["h", "cohort"])
    print("Forward close-to-close returns by horizon (weeks):\n")
    print(out.to_string())

    # Robustness cut 1: non-overlapping signals — keep a ticker's first
    # signal only when another signal fired within the prior 4 weeks.
    sig_sorted = signal.sort_values(["Ticker", "week_start"])
    last_fire = {}
    keep = []
    for _, r in sig_sorted.iterrows():
        prev = last_fire.get(r["Ticker"])
        if prev is None or (r["week_start"] - prev).days > 28:
            keep.append(True)
            last_fire[r["Ticker"]] = r["week_start"]
        else:
            keep.append(False)
    fresh = sig_sorted[keep]
    print(
        f"\nNon-overlapping signals (>=4wk cooldown): {len(fresh):,} "
        f"of {len(signal):,}\n"
    )
    rows = []
    for h in (1, 2, 3, 4):
        col = f"fwd{h}"
        r = fresh.dropna(subset=[col])
        ret = r[col] / r["week_close"] - 1
        s = _summarize("StrongAccel first-signal", ret)
        s["h"] = h
        rows.append(s)
    print(pd.DataFrame(rows).set_index("h").to_string())

    # Robustness cut 2: distribution sanity — worst/best quartiles at
    # the 4-week horizon.
    r4 = signal.dropna(subset=["fwd4"])
    ret4 = r4["fwd4"] / r4["week_close"] - 1
    if len(ret4):
        q = ret4.quantile([0.05, 0.25, 0.5, 0.75, 0.95])
        print("\n4-week return distribution (signal):", flush=True)
        print((q * 100).round(1).to_string())


if __name__ == "__main__":
    main()
