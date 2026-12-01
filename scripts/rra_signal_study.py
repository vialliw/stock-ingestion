"""
=============================================================================
RRA-EDGE — RRA signal-efficacy event study (RRG-EDGE-T1)
=============================================================================

Question: does ANY RRA metric have real predictive edge over SPY before
we trust it for portfolio construction?  Both portfolio variants
(cal-1.0 and the cal-2.0 candidate) lost to SPY at book level — this
study isolates signal-level efficacy.

Method
------
* Universe: ``rrg_portfolio.build_universe()`` (99-ETF preset, SGOV
  included — it is a universe member with valid metrics; disclosed in
  the report).
* Prices: ``rp._load_prices(date(2013,1,1))`` — weekly_close pivot over
  ~2011-07 → 2026-12-04 (550-day warm-up for the RRG chain).
* Metrics: ``rp.compute_metric_frames(pivot, universe, "SPY", 14,
  min_valid=ceil(0.5*99)=50)`` — verbatim ``compute_rrg`` definitions,
  the T6/T7 relaxed index (a week is kept when >=50 universe tickers
  carry finite ratio AND momentum).
* Eval window: every weekly date on that relaxed index.
* Forward returns on the weekly pivot grid: ``ret_h = Close_{t+h} /
  Close_t - 1``, ``excess_h = ret_h - SPY_ret_h``, h in {1, 4, 13}
  weeks.  Events within h weeks of the last date are skipped
  automatically (shift leaves NaN, and the stats count only finite
  joint observations).

Signals (state + event)
-----------------------
* All 16 directed quadrant transitions (prev -> cur), the RRA-cycle
  four highlighted (IMPROVING->LEADING "golden cross" etc.).
* rs_ratio / rs_momentum crosses of 100, plus the engine's alt entry
  (momentum cross-up while ratio >= 100).
* Heading flips to NE (up-right) and SW (down-left).
* Quadrant residence states (the most basic test: does being in
  LEADING predict next-week outperformance?).
* vel_dir ACCELERATING vs DECELERATING states.
* lead_w persistence buckets while LEADING (1-2 / 3-6 / 7+ weeks of
  the trailing 12).

Statistics per signal x horizon: n, mean/median absolute forward
return, mean/median excess-vs-SPY forward return, hit rate
P(excess>0), excess std, and a rough t-stat mean/SE.  The baseline is
the same table computed over ALL valid-metric ticker-weeks — i.e.
"holding a random universe ETF".

CLI::

    python scripts/rra_signal_study.py [--out PATH] [--no-write]

The report lands at ``docs/rra/rra_signal_efficacy.md`` by default.
All study logic is pure pandas on caller-supplied frames — only
``main`` touches the Flight server, so unit tests need no Flight
dependency.

Author: stock-ingestion RRG-EDGE-T1
=============================================================================
"""

from __future__ import annotations

import argparse
import math
import sys
from datetime import date
from pathlib import Path
from typing import Dict, Optional, Sequence

# Repo-root + scripts-dir on sys.path regardless of caller cwd —
# same header as scripts/rrg_portfolio.py.
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _REPO_ROOT)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd

BENCHMARK = "SPY"
HORIZONS = (1, 4, 13)
EVAL_START = date(2013, 1, 1)
MIN_VALID_FRAC = 0.5
MIN_N_REPORT = 20
# Bonferroni-style screen over roughly 35 signals x 3 horizons ~= 105
# tests.  The exact normal critical value is close to 3.5; keep the
# conservative round number used in the report's multiple-testing bar.
EDGE_T_BAR = 3.5
CONVENTIONAL_T_BAR = 2.0
QUADRANTS = ("LEADING", "WEAKENING", "LAGGING", "IMPROVING")
# The clockwise RRA cycle — the canonical rotation story.
CYCLE_FOUR = ("IMPROVING→LEADING", "LEADING→WEAKENING",
              "WEAKENING→LAGGING", "LAGGING→IMPROVING")
OUT_PATH = Path(_REPO_ROOT) / "docs" / "rra" / "rra_signal_efficacy.md"
COMPOSITE_OUT_PATH = Path(_REPO_ROOT) / "docs" / "rra" / \
    "rra_signal_efficacy_composites.md"
FADE_OUT_PATH = Path(_REPO_ROOT) / "docs" / "rra" / \
    "rra_signal_efficacy_fade.md"
# RRG-EDGE-T2 is a small pre-registered family: 15 composite
# constructs x 3 horizons = 45 inferable table rows.  Use the strict
# end of the requested ~3.0-3.3 range; 3.3 is approximately the
# two-sided Bonferroni bar for 45 correlated-but-treated-as-separate
# horizon cells and is deliberately conservative.
COMPOSITE_EDGE_T_BAR = 3.3
# RRG-EDGE-T3 pre-registers 18 fade/mean-reversion constructs x 3
# horizons = 54 inferable cells.  The exact two-sided Bonferroni normal
# critical value is about 3.36; use a conservative rounded 3.4 bar.
FADE_EDGE_T_BAR = 3.4
LOW_POWER_N = 100
# Calendar-gap-aware inference is mandatory in composite verdict wording
# when event-week observations occupy less than this share of the metric
# calendar.  At/above it the contiguous approximation is used in wording;
# both statistics are still tabled for every composite row.
SPARSE_COVERAGE_THRESHOLD = 0.30


# ------------------------------------------------------------------
# Forward returns
# ------------------------------------------------------------------


def forward_return_frames(pivot: pd.DataFrame, benchmark: str,
                          horizons=HORIZONS) -> Dict[int, tuple]:
    """``{h: (ret_frame, excess_frame)}`` aligned on the pivot index.

    ``ret[t] = Close[t+h]/Close[t] - 1`` per column; ``excess`` is the
    same minus the benchmark's h-week return.  The last h rows of each
    frame are NaN, which is exactly the required horizon masking —
    ``summarize`` only counts joint-finite observations.
    """
    spy = pivot[benchmark]
    out = {}
    # justified: 3-element horizon parameter; each iteration is a
    # full-frame vectorized shift — no per-cell loop exists.
    for h in horizons:
        ret = pivot.shift(-h) / pivot - 1.0
        spy_ret = spy.shift(-h) / spy - 1.0
        out[h] = (ret, ret.sub(spy_ret, axis=0))
    return out


# ------------------------------------------------------------------
# Event / state masks (bool frames on the metric index x universe)
# ------------------------------------------------------------------


def build_event_masks(frames: dict) -> Dict[str, Dict[str, pd.DataFrame]]:
    """family -> {signal_name: boolean mask DataFrame}.

    Every mask lives on ``frames['ratio']``'s index x columns — the
    relaxed clean index and the resolved universe.  NaN metrics can
    never produce a True (NaN comparisons are False), so late-IPO
    tickers simply generate no events before their metrics exist.
    """
    ratio, momo = frames["ratio"], frames["momo"]
    ratio_p, momo_p = frames["ratio_prev"], frames["momo_prev"]
    quad, quad_p = frames["quadrant"], frames["quadrant_prev"]
    heading = frames["heading"]
    heading_p = heading.shift(1)
    vel_dir = frames["vel_dir"]
    velocity = frames["velocity"]
    lead_w = frames["lead_w"]
    valid = ratio.notna() & momo.notna()
    vel_ok = valid & velocity.notna() & velocity.shift(1).notna()

    families: Dict[str, Dict[str, pd.DataFrame]] = {}

    # 1. All 16 directed quadrant transitions prev -> cur (the four
    #    same-quadrant "continuations" included for completeness —
    #    the residence family covers the pure state view).
    trans: Dict[str, pd.DataFrame] = {}
    for prev in QUADRANTS:  # constant tuple — small fixed category set.
        for cur in QUADRANTS:  # constant tuple — small fixed category set.
            trans[f"{prev}→{cur}"] = (quad_p == prev) & (quad == cur)
    families["transitions"] = trans

    # 2. 100-crosses on rs_ratio and rs_momentum + engine alt entry.
    families["ratio_cross"] = {
        "rs_ratio ↑100 (prev<100 → ≥100)": (ratio_p < 100) & (ratio >= 100),
        "rs_ratio ↓100 (prev≥100 → <100)": (ratio_p >= 100) & (ratio < 100),
    }
    families["momentum_cross"] = {
        "rs_momentum ↑100 (prev<100 → ≥100)":
            (momo_p < 100) & (momo >= 100),
        "rs_momentum ↓100 (prev≥100 → <100)":
            (momo_p >= 100) & (momo < 100),
        "momentum ↑100 while ratio≥100 (alt entry)":
            (momo_p < 100) & (momo >= 100) & (ratio >= 100),
    }

    # 3. Heading flips: becomes NE / becomes SW.  prev must exist and
    #    differ — a first-ever NE week is an appearance, not a flip.
    families["heading_flip"] = {
        "heading → NE (↗)":
            heading_p.notna() & (heading_p != "NE") & (heading == "NE"),
        "heading → SW (↙)":
            heading_p.notna() & (heading_p != "SW") & (heading == "SW"),
    }

    # 4. Quadrant residence — the state test (forward return while the
    #    ticker sits in each quadrant, no transition required).
    families["residence"] = {q: (quad == q) for q in QUADRANTS}

    # 5. Velocity direction states (gated on finite velocity and its
    #    prior — the first valid week would otherwise be a spurious
    #    DECELERATING because NaN > NaN is False).
    families["vel_dir"] = {
        "ACCELERATING": (vel_dir == "ACCELERATING") & vel_ok,
        "DECELERATING": (vel_dir == "DECELERATING") & vel_ok,
    }

    # 6. lead_w persistence buckets while currently LEADING — does a
    #    longer residence help, or is the move already over?
    families["lead_buckets"] = {
        "LEADING, lead_w 1–2":
            (quad == "LEADING") & (lead_w >= 1) & (lead_w <= 2),
        "LEADING, lead_w 3–6":
            (quad == "LEADING") & (lead_w >= 3) & (lead_w <= 6),
        "LEADING, lead_w 7+": (quad == "LEADING") & (lead_w >= 7),
    }

    return families


# ------------------------------------------------------------------
# RRG-EDGE-T2 composite masks — early rotation with thrust
# ------------------------------------------------------------------


def _transition_mask(frames: dict, prev: str, cur: str) -> pd.DataFrame:
    """Directed quadrant transition ``prev -> cur`` at the metric week."""
    return (frames["quadrant_prev"] == prev) & (frames["quadrant"] == cur)


def _finite_masked_values(values: pd.DataFrame,
                          mask: pd.DataFrame) -> np.ndarray:
    """Flatten finite ``values`` cells selected by a boolean mask."""
    sel = mask.fillna(False).astype(bool) & values.notna()
    arr = np.asarray(values.where(sel).to_numpy(), dtype=float).ravel()
    return arr[np.isfinite(arr)]


def _pooled_velocity_quantiles(velocity: pd.DataFrame,
                               transition: pd.DataFrame,
                               probs=(0.5, 0.75, 0.9,
                                      1.0 / 3.0, 2.0 / 3.0)) -> dict:
    """Full-sample pooled quantiles of velocity at transition events.

    This is the primary RRG-EDGE-T2 definition requested by the task:
    velocity is measured in the event week, and the quantile breakpoints
    are computed over the pooled distribution of velocities at *all*
    events of that same transition type across tickers and weeks.
    """
    vals = _finite_masked_values(velocity, transition)
    if vals.size == 0:
        return {p: np.nan for p in probs}
    return {p: float(np.quantile(vals, p)) for p in probs}


def _cross_sectional_velocity_rank(frames: dict) -> pd.DataFrame:
    """Within-week percentile rank of velocity across the valid universe.

    This is the cheap cross-sectional alternative to the pooled
    full-event distribution: at each week, rank every metric-valid
    ticker by that week's velocity.  High ranks mean high thrust relative
    to the contemporaneous universe rather than relative to all historical
    transition events.  Average ties are pandas' default.
    """
    velocity = frames["velocity"]
    valid = frames["ratio"].notna() & frames["momo"].notna() \
        & velocity.notna()
    return velocity.where(valid).rank(axis=1, pct=True)


def build_composite_event_masks(frames: dict) -> tuple:
    """Build the pre-registered RRG-EDGE-T2 composite family.

    Returns ``(families, meta)`` where ``families`` has the same nested
    shape as :func:`build_event_masks` and ``meta`` records the exact
    quantile breakpoints/event counts used.  Quantile breakpoints are
    transition-specific: LAGGING→IMPROVING rows use the pooled velocity
    distribution at all LAGGING→IMPROVING events, while the golden-cross
    control uses the same construction over IMPROVING→LEADING events.
    That preserves the meaning of top-50/25/10% within each transition
    family and is stated explicitly in the report.
    """
    velocity = frames["velocity"]
    finite_vel = velocity.notna()
    ne = frames["heading"] == "NE"
    l2i = _transition_mask(frames, "LAGGING", "IMPROVING")
    i2l = _transition_mask(frames, "IMPROVING", "LEADING")
    xs_rank = _cross_sectional_velocity_rank(frames)

    def pooled_parts(label: str, base: pd.DataFrame) -> tuple:
        qs = _pooled_velocity_quantiles(velocity, base)
        q50, q75, q90 = qs[0.5], qs[0.75], qs[0.9]
        parts = {
            f"{label} × NE × velocity top-50% pooled":
                base & ne & finite_vel & (velocity >= q50),
            f"{label} × NE × velocity top-25% pooled":
                base & ne & finite_vel & (velocity >= q75),
            f"{label} × NE × velocity top-10% pooled":
                base & ne & finite_vel & (velocity >= q90),
        }
        return parts, qs

    li_pooled, li_qs = pooled_parts("LAGGING→IMPROVING", l2i)
    il_pooled, il_qs = pooled_parts("IMPROVING→LEADING", i2l)

    li_q50, li_q33, li_q67 = li_qs[0.5], li_qs[1.0 / 3.0], \
        li_qs[2.0 / 3.0]
    li_xs = {
        "LAGGING→IMPROVING × NE × velocity top-50% cross-sectional":
            l2i & ne & finite_vel & (xs_rank >= 0.50),
        "LAGGING→IMPROVING × NE × velocity top-25% cross-sectional":
            l2i & ne & finite_vel & (xs_rank >= 0.75),
        "LAGGING→IMPROVING × NE × velocity top-10% cross-sectional":
            l2i & ne & finite_vel & (xs_rank >= 0.90),
    }
    decomposition = {
        "LAGGING→IMPROVING velocity tercile low (all headings)":
            l2i & finite_vel & (velocity < li_q33),
        "LAGGING→IMPROVING velocity tercile mid (all headings)":
            l2i & finite_vel & (velocity >= li_q33)
            & (velocity < li_q67),
        "LAGGING→IMPROVING velocity tercile high (all headings)":
            l2i & finite_vel & (velocity >= li_q67),
        "LAGGING→IMPROVING × NE × velocity bottom-50% pooled "
        "(negative control)":
            l2i & ne & finite_vel & (velocity < li_q50),
        "LAGGING→IMPROVING × NE (no velocity filter)":
            l2i & ne,
        "LAGGING→IMPROVING × velocity top-50% pooled "
        "(no heading filter)":
            l2i & finite_vel & (velocity >= li_q50),
    }

    families = {
        "LAGGING→IMPROVING headline composites": {**li_pooled, **li_xs},
        "IMPROVING→LEADING golden-cross controls": il_pooled,
        "LAGGING→IMPROVING velocity decomposition": decomposition,
    }
    meta = {
        "LAGGING→IMPROVING": {
            "transition_events": int(l2i.to_numpy().sum()),
            "velocity_events": int(_finite_masked_values(velocity, l2i).size),
            "pooled_quantiles": li_qs,
        },
        "IMPROVING→LEADING": {
            "transition_events": int(i2l.to_numpy().sum()),
            "velocity_events": int(_finite_masked_values(velocity, i2l).size),
            "pooled_quantiles": il_qs,
        },
        "cross_sectional_definition":
            "per-week percentile rank of velocity across all metric-valid "
            "universe tickers; top-x% means rank >= 1-x",
    }
    return families, meta


# ------------------------------------------------------------------
# RRG-EDGE-T3 fade masks — overextension and mirror mean-reversion
# ------------------------------------------------------------------


def build_fade_event_masks(frames: dict) -> Dict[str, Dict[str, pd.DataFrame]]:
    """Build the pre-registered RRG-EDGE-T3 fade-signal family.

    Definitions are deliberately simple state masks, not transition events:

    * rs_ratio distance-from-100 buckets use left-closed upper bins
      ``[lo, hi)``. Lower bins are also left-closed except that 90–95 is
      ``(90, 95)`` so the stated ≤90 tail does not overlap it. Exact
      boundary equality is measure-zero in the real floating metric data
      and is documented in the report.
    * ``lead_w`` is the trailing 12-week count of LEADING weeks supplied by
      the metric engine.  Following the task specification, rolling-over
      composites are **not** gated on still being in the LEADING quadrant:
      a ticker can be extended by recent LEADING residence while already
      rotating into WEAKENING.
    * ``lag_w`` mirror buckets are gated on currently LAGGING, exactly
      mirroring T1's lead-bucket construction.
    """
    ratio = frames["ratio"]
    heading = frames["heading"]
    quadrant = frames["quadrant"]
    lead_w = frames["lead_w"]
    lag_w = frames["lag_w"]

    upper = {
        "rs_ratio 100–102 (mild stretch)":
            (ratio >= 100.0) & (ratio < 102.0),
        "rs_ratio 102–105 (moderate stretch)":
            (ratio >= 102.0) & (ratio < 105.0),
        "rs_ratio 105–110 (large stretch)":
            (ratio >= 105.0) & (ratio < 110.0),
        "rs_ratio ≥110 (extreme stretch)": ratio >= 110.0,
    }
    lower = {
        "rs_ratio 98–100 (mild discount)":
            (ratio >= 98.0) & (ratio < 100.0),
        "rs_ratio 95–98 (moderate discount)":
            (ratio >= 95.0) & (ratio < 98.0),
        "rs_ratio 90–95 (large discount)":
            (ratio > 90.0) & (ratio < 95.0),
        "rs_ratio ≤90 (extreme discount)": ratio <= 90.0,
    }

    extended = lead_w >= 7.0
    rolling = {
        "lead_w 7+ × heading NE (persistent extended leader)":
            extended & (heading == "NE"),
        "lead_w 7+ × heading SE (extended, momentum slipping)":
            extended & (heading == "SE"),
        "lead_w 7+ × heading SW (extended rollover)":
            extended & (heading == "SW"),
        "lead_w 7+ × heading NW (extended weakening)":
            extended & (heading == "NW"),
        "lead_w 7+ × heading SE/SW (exact rollover hypothesis)":
            extended & heading.isin(("SE", "SW")),
    }

    lagging = quadrant == "LAGGING"
    lag_buckets = {
        "LAGGING, lag_w 1–2":
            lagging & (lag_w >= 1.0) & (lag_w <= 2.0),
        "LAGGING, lag_w 3–6":
            lagging & (lag_w >= 3.0) & (lag_w <= 6.0),
        "LAGGING, lag_w 7+": lagging & (lag_w >= 7.0),
    }

    stretch_rollover = {
        "rs_ratio ≥105 × heading SW (stretch rollover)":
            (ratio >= 105.0) & (heading == "SW"),
        "rs_ratio ≤95 × heading NE (oversold turn-up)":
            (ratio <= 95.0) & (heading == "NE"),
    }

    return {
        "rs_ratio upper stretch levels": upper,
        "rs_ratio lower mirror levels": lower,
        "lead_w 7+ rolling-over composites": rolling,
        "lag_w mirror buckets": lag_buckets,
        "stretch × rollover composites": stretch_rollover,
    }


def baseline_mask(frames: dict) -> pd.DataFrame:
    """The unconditional pool: every ticker-week with valid metrics —
    i.e. 'holding a random universe ETF'."""
    return frames["ratio"].notna() & frames["momo"].notna()


# ------------------------------------------------------------------
# Statistics
# ------------------------------------------------------------------


def summarize(mask: pd.DataFrame, ret: pd.DataFrame,
              exc: pd.DataFrame) -> dict:
    """Stats for one (signal mask, horizon) pair.

    Counts only ticker-weeks where the event fires AND both the
    absolute and excess forward return are finite — which is what
    skips events within h weeks of the series end.
    """
    r_f = ret.reindex(mask.index)
    e_f = exc.reindex(mask.index)
    sel = mask.reindex(mask.index).fillna(False).astype(bool) \
        & r_f.notna() & e_f.notna()
    sel_np = sel.to_numpy()
    r = r_f.to_numpy()[sel_np]
    e = e_f.to_numpy()[sel_np]
    n = int(r.size)
    if n == 0:
        return {"n": 0, "ret_mean": np.nan, "ret_med": np.nan,
                "exc_mean": np.nan, "exc_med": np.nan,
                "exc_std": np.nan, "hit": np.nan, "t": np.nan}
    sd = float(e.std(ddof=1)) if n > 1 else np.nan
    mean_e = float(e.mean())
    t = mean_e / (sd / math.sqrt(n)) if sd and sd > 0 else np.nan
    return {"n": n, "ret_mean": float(r.mean()),
            "ret_med": float(np.median(r)),
            "exc_mean": mean_e, "exc_med": float(np.median(e)),
            "exc_std": sd, "hit": float((e > 0).mean()), "t": t}


def weekly_differential_series(mask: pd.DataFrame,
                               base_mask: pd.DataFrame,
                               exc: pd.DataFrame) -> pd.Series:
    """Per-week cross-sectional mean differential vs the baseline pool.

    For each metric week ``t`` this computes

    ``mean(excess[t, signal tickers]) - mean(excess[t, all valid tickers])``

    purely cross-sectionally.  Weeks with no finite signal observations
    are absent from the returned series.  This is the unit of cluster-
    robust inference: ticker-level clustering inside a week is averaged
    away before any time-series statistic is computed.
    """
    cols = mask.columns
    ex = exc.reindex(index=mask.index, columns=cols)
    m = mask.fillna(False).astype(bool)
    b = base_mask.reindex(index=mask.index, columns=cols) \
        .fillna(False).astype(bool)
    sig_mean = ex.where(m).mean(axis=1)
    base_mean = ex.where(b).mean(axis=1)
    return (sig_mean - base_mean).dropna()


def newey_west_mean_t(series, lag: int) -> dict:
    """Mean, naive time-series t, and Newey-West t of a weekly series.

    ``lag`` is the maximum autocovariance lag in the Bartlett-weighted
    long-run variance.  In this study it is set to the forward horizon
    in weeks (h), because h-week overlapping returns are mechanically
    autocorrelated.  Autocovariances use the conventional ``/ n``
    denominator, matching common HAC implementations.
    """
    x = pd.Series(series).dropna().astype(float).to_numpy()
    n = int(x.size)
    if n == 0:
        return {"n_weeks": 0, "mean": np.nan, "naive_t": np.nan,
                "nw_t": np.nan, "lag": int(lag), "lrv": np.nan}
    mean = float(x.mean())
    if n < 2:
        return {"n_weeks": n, "mean": mean, "naive_t": np.nan,
                "nw_t": np.nan, "lag": int(lag), "lrv": np.nan}
    sd = float(x.std(ddof=1))
    naive_t = mean / (sd / math.sqrt(n)) if sd > 0 else np.nan
    z = x - mean
    lrv = float(np.dot(z, z) / n)
    max_lag = min(int(lag), n - 1)
    # range() is an exempt small parameter loop: at most 13 covariance
    # lags, independent of the data size.
    for ell in range(1, max_lag + 1):
        gamma = float(np.dot(z[ell:], z[:-ell]) / n)
        weight = 1.0 - ell / (max_lag + 1.0)
        lrv += 2.0 * weight * gamma
    nw_t = mean / math.sqrt(lrv / n) if lrv > 0 else np.nan
    return {"n_weeks": n, "mean": mean, "naive_t": naive_t,
            "nw_t": nw_t, "lag": int(max_lag), "lrv": lrv}


def gap_aware_newey_west_mean_t(series, calendar_index, lag: int) -> dict:
    """Calendar-gap-aware Newey-West inference for an irregular series.

    ``series`` contains observations only at event weeks.  Rather than
    compressing those observations into adjacent time steps, autocovariance
    lag ``ell`` is formed only from observation pairs exactly ``ell`` weeks
    apart on ``calendar_index``.  Two denominator variants are reported:

    * ``pair`` — pair-normalized covariance, dividing each lag sum by the
      number of valid exact-calendar pairs at that lag;
    * ``conservative`` — the conventional ``/ n`` denominator, which treats
      unavailable pairs as contributing zero.

    The mean and standard-error scaling still use the number of observed
    event weeks ``n``.  Missing calendar weeks therefore widen the spacing
    of covariance pairs instead of being fabricated as zero observations.
    """
    xs = pd.Series(series).dropna().astype(float)
    x = xs.to_numpy()
    n = int(x.size)
    empty = {"n_weeks": n, "mean": np.nan,
             "pair_nw_t": np.nan, "pair_lrv": np.nan,
             "conservative_nw_t": np.nan, "conservative_lrv": np.nan,
             "lag": int(lag)}
    if n == 0:
        return empty
    mean = float(x.mean())
    empty["mean"] = mean
    if n < 2:
        return empty

    cal = pd.Index(calendar_index)
    positions = cal.get_indexer(xs.index)
    if np.any(positions < 0):
        raise ValueError("series index is not a subset of calendar_index")
    if len(np.unique(positions)) != n:
        raise ValueError("series index must be unique on the calendar")

    z = x - mean
    gamma0 = float(np.dot(z, z) / n)
    pair_lrv = gamma0
    conservative_lrv = gamma0
    max_lag = min(int(lag), n - 1)
    offsets = positions[:, None] - positions[None, :]
    products = z[:, None] * z[None, :]
    # range() is an exempt small parameter loop: at most 13 covariance
    # lags.  Each lag uses vectorized matrix extraction over the small
    # weekly-observation array; there is no per-data-cell Python loop.
    for ell in range(1, max_lag + 1):
        exact_pairs = np.triu(np.abs(offsets) == ell, k=1)
        pair_count = int(exact_pairs.sum())
        pair_sum = float(products[exact_pairs].sum())
        pair_gamma = pair_sum / pair_count if pair_count else 0.0
        conservative_gamma = pair_sum / n
        weight = 1.0 - ell / (max_lag + 1.0)
        pair_lrv += 2.0 * weight * pair_gamma
        conservative_lrv += 2.0 * weight * conservative_gamma

    pair_t = mean / math.sqrt(pair_lrv / n) if pair_lrv > 0 else np.nan
    cons_t = mean / math.sqrt(conservative_lrv / n) \
        if conservative_lrv > 0 else np.nan
    return {"n_weeks": n, "mean": mean,
            "pair_nw_t": pair_t, "pair_lrv": pair_lrv,
            "conservative_nw_t": cons_t,
            "conservative_lrv": conservative_lrv,
            "lag": int(max_lag)}


def cluster_stats(mask: pd.DataFrame, base_mask: pd.DataFrame,
                  exc: pd.DataFrame, horizon: int,
                  calendar_index=None) -> dict:
    """Weekly differential series plus Newey-West inference.

    When ``calendar_index`` is supplied, also compute exact-calendar
    gap-aware NW sensitivities and event-week coverage.  The contiguous
    statistic remains unchanged for comparability with the original
    RRG-EDGE-T1 machinery.
    """
    series = weekly_differential_series(mask, base_mask, exc)
    out = newey_west_mean_t(series, lag=horizon)
    out["series"] = series
    if calendar_index is not None:
        cal_len = len(pd.Index(calendar_index))
        gap = gap_aware_newey_west_mean_t(series, calendar_index,
                                          lag=horizon)
        out.update(gap)
        out["calendar_weeks"] = int(cal_len)
        out["coverage"] = float(len(series) / cal_len) if cal_len else np.nan
    return out


def paired_differential_contrast(high_mask: pd.DataFrame,
                                 low_mask: pd.DataFrame,
                                 base_mask: pd.DataFrame,
                                 exc: pd.DataFrame,
                                 horizon: int,
                                 calendar_index=None) -> dict:
    """Paired weekly high-minus-low thrust contrast.

    First compute each mask's weekly signal-minus-baseline differential,
    then subtract the low-velocity series from the high-velocity series on
    weeks where BOTH are observable.  Because the same week's baseline mean
    appears in both terms it cancels exactly; this is therefore the direct
    cross-sectional high-thrust-minus-low-thrust contrast rather than two
    separate each-vs-baseline tests.
    """
    high = weekly_differential_series(high_mask, base_mask, exc)
    low = weekly_differential_series(low_mask, base_mask, exc)
    both = pd.concat([high.rename("high"), low.rename("low")],
                     axis=1, join="inner").dropna()
    series = both["high"] - both["low"]
    out = newey_west_mean_t(series, lag=horizon)
    out["series"] = series
    out["shared_weeks"] = int(len(series))
    if calendar_index is not None:
        cal_len = len(pd.Index(calendar_index))
        gap = gap_aware_newey_west_mean_t(series, calendar_index,
                                          lag=horizon)
        out.update(gap)
        out["calendar_weeks"] = int(cal_len)
        out["coverage"] = float(len(series) / cal_len) if cal_len else np.nan
    return out


def run_study(frames: dict, fwd: Dict[int, tuple]) -> dict:
    """Full study on pre-computed metric frames + forward frames.

    Returns ``{"baseline": {h: stats}, "families": {fam: {sig: {h:
    stats}}}, "masks": ...}``.
    """
    masks = build_event_masks(frames)
    base = baseline_mask(frames)
    baseline = {h: summarize(base, ret, exc)
                for h, (ret, exc) in fwd.items()}
    families = {}
    # justified: ~35 signal masks x 3 horizons; each summarize/cluster
    # calculation is a vectorized masked reduction — the loop only
    # enumerates the small signal catalogue, not the data.
    for fam, sigs in masks.items():
        families[fam] = {}
        for sig, m in sigs.items():
            hs = {}
            for h, (ret, exc) in fwd.items():
                stats = summarize(m, ret, exc)
                stats["cluster"] = cluster_stats(m, base, exc, h)
                hs[h] = stats
            families[fam][sig] = hs
    return {"baseline": baseline, "families": families, "masks": masks,
            "baseline_mask": base}


def run_composite_study(frames: dict, fwd: Dict[int, tuple]) -> dict:
    """Run the small pre-registered RRG-EDGE-T2 composite family.

    Uses exactly the same forward-return, baseline, weekly cross-sectional
    differential, and Newey-West machinery as :func:`run_study`; only the
    signal catalogue differs.
    """
    masks, meta = build_composite_event_masks(frames)
    base = baseline_mask(frames)
    baseline = {h: summarize(base, ret, exc)
                for h, (ret, exc) in fwd.items()}
    families = {}
    # justified: 15 pre-registered composite masks x 3 horizons; every
    # cell calculation is a vectorized masked reduction. The loops only
    # enumerate the fixed signal catalogue/horizon parameters.
    for fam, sigs in masks.items():
        families[fam] = {}
        for sig, m in sigs.items():
            hs = {}
            for h, (ret, exc) in fwd.items():
                stats = summarize(m, ret, exc)
                stats["cluster"] = cluster_stats(
                    m, base, exc, h, calendar_index=m.index)
                hs[h] = stats
            families[fam][sig] = hs

    headline = families["LAGGING→IMPROVING headline composites"]
    decomp = families["LAGGING→IMPROVING velocity decomposition"]
    bottom_name = ("LAGGING→IMPROVING × NE × velocity bottom-50% pooled "
                   "(negative control)")
    contrast_names = {
        "top-50%": "LAGGING→IMPROVING × NE × velocity top-50% pooled",
        "top-25%": "LAGGING→IMPROVING × NE × velocity top-25% pooled",
        "top-10%": "LAGGING→IMPROVING × NE × velocity top-10% pooled",
    }
    direct_contrasts = {}
    # justified: fixed 3 thrust levels x 3 horizons; each contrast uses
    # vectorized weekly cross-sectional reductions. The loops enumerate
    # report parameters only, never ticker/week cells.
    for label, sig in contrast_names.items():
        direct_contrasts[label] = {}
        for h, (_, exc) in fwd.items():
            direct_contrasts[label][h] = paired_differential_contrast(
                masks["LAGGING→IMPROVING headline composites"][sig],
                masks["LAGGING→IMPROVING velocity decomposition"][bottom_name],
                base, exc, h, calendar_index=base.index)
    return {"baseline": baseline, "families": families, "masks": masks,
            "baseline_mask": base, "meta": meta,
            "direct_contrasts": direct_contrasts}


def run_fade_study(frames: dict, fwd: Dict[int, tuple]) -> dict:
    """Run the pre-registered RRG-EDGE-T3 overextension/fade family.

    The statistical machinery is intentionally identical to T2: event/state
    mask → forward returns → per-week cross-sectional signal-minus-baseline
    differential → contiguous Newey-West plus exact-calendar gap-aware
    sensitivities.  Direct paired contrasts are included for attribution:
    extreme-vs-mild stretch, rollover-vs-persistent-heading, and
    heading-conditioned stretch vs the same stretch without that heading.
    """
    masks = build_fade_event_masks(frames)
    base = baseline_mask(frames)
    baseline = {h: summarize(base, ret, exc)
                for h, (ret, exc) in fwd.items()}
    families = {}
    # justified: 18 pre-registered state masks x 3 horizons; every cell
    # calculation is a vectorized masked reduction. The loops enumerate
    # the fixed signal catalogue/horizon parameters only.
    for fam, sigs in masks.items():
        families[fam] = {}
        for sig, m in sigs.items():
            hs = {}
            for h, (ret, exc) in fwd.items():
                stats = summarize(m, ret, exc)
                stats["cluster"] = cluster_stats(
                    m, base, exc, h, calendar_index=m.index)
                hs[h] = stats
            families[fam][sig] = hs

    upper = masks["rs_ratio upper stretch levels"]
    lower = masks["rs_ratio lower mirror levels"]
    rolling = masks["lead_w 7+ rolling-over composites"]
    stretch = masks["stretch × rollover composites"]
    ratio = frames["ratio"]
    heading = frames["heading"]

    contrast_specs = {
        "extreme upper stretch minus mild upper stretch": (
            upper["rs_ratio ≥110 (extreme stretch)"],
            upper["rs_ratio 100–102 (mild stretch)"]),
        "extreme lower discount minus mild lower discount": (
            lower["rs_ratio ≤90 (extreme discount)"],
            lower["rs_ratio 98–100 (mild discount)"]),
        "lead7 SE/SW rollover minus lead7 NE persistence": (
            rolling["lead_w 7+ × heading SE/SW (exact rollover hypothesis)"],
            rolling["lead_w 7+ × heading NE (persistent extended leader)"]),
        "lead7 SW minus lead7 NE": (
            rolling["lead_w 7+ × heading SW (extended rollover)"],
            rolling["lead_w 7+ × heading NE (persistent extended leader)"]),
        "stretch SW minus stretch not-SW": (
            stretch["rs_ratio ≥105 × heading SW (stretch rollover)"],
            (ratio >= 105.0) & (heading != "SW") & heading.notna()),
        "oversold NE minus oversold not-NE": (
            stretch["rs_ratio ≤95 × heading NE (oversold turn-up)"],
            (ratio <= 95.0) & (heading != "NE") & heading.notna()),
    }
    direct_contrasts = {}
    # justified: fixed 6 attribution contrasts x 3 horizons; the loop
    # enumerates report parameters while each calculation is vectorized.
    for label, (high_mask, low_mask) in contrast_specs.items():
        direct_contrasts[label] = {}
        for h, (_, exc) in fwd.items():
            direct_contrasts[label][h] = paired_differential_contrast(
                high_mask, low_mask, base, exc, h,
                calendar_index=base.index)

    return {"baseline": baseline, "families": families, "masks": masks,
            "baseline_mask": base, "direct_contrasts": direct_contrasts}


# ------------------------------------------------------------------
# Report rendering
# ------------------------------------------------------------------


def _pct(x, digits=2) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) \
        else f"{x * 100:+.{digits}f}%"


def _num(x, digits=2) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) \
        else f"{x:.{digits}f}"


def _pct_plain(x, digits=2) -> str:
    """Percentage formatter without a forced plus sign — used for hit
    rates and standard deviations, which are not signed returns."""
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) \
        else f"{x * 100:.{digits}f}%"


def _cluster(s: dict) -> dict:
    return s.get("cluster", {"mean": np.nan, "naive_t": np.nan,
                             "nw_t": np.nan, "n_weeks": 0,
                             "lag": np.nan})


def _dir_label(s: dict, differential: float) -> str:
    """Neutral direction of travel from the sign of the tabled
    signal-vs-baseline ``Δexc`` differential.  This deliberately does
    NOT use raw-vs-SPY t: the whole equal-weight pool lags SPY, so raw
    signs mostly measure universe drag.  These labels are descriptive
    only — the word 'edge' is reserved for the NW + multiple-testing
    bar."""
    d = differential
    if s["n"] == 0 or np.isnan(d):
        return "—"
    if d > 0:
        return "LONG-lean"
    if d < 0:
        return "SHORT-lean"
    return "flat"


def _diff(s: dict, b: dict) -> tuple:
    """Signal-vs-baseline differential: ``(mean_exc - baseline_mean_exc,
    Welch-style t)``.  This is the 'edge over holding a random universe
    ETF' measure — the raw t only measures 'vs SPY', and the whole
    equal-weight pool trails SPY, so the differential is the honest
    signal-efficacy number."""
    if s["n"] < 1 or b["n"] < 1 or np.isnan(s["exc_mean"]) \
            or np.isnan(b["exc_mean"]):
        return np.nan, np.nan
    d = s["exc_mean"] - b["exc_mean"]
    var = 0.0
    if s["n"] > 1 and not np.isnan(s["exc_std"]):
        var += s["exc_std"] ** 2 / s["n"]
    if b["n"] > 1 and not np.isnan(b["exc_std"]):
        var += b["exc_std"] ** 2 / b["n"]
    return d, (d / math.sqrt(var) if var > 0 else np.nan)


def _stats_table(sig_stats: Dict[str, Dict[int, dict]], baseline: dict,
                 horizons=HORIZONS, min_n: int = 0) -> list:
    """Markdown rows: one per (signal, horizon).

    ``Δexc``/``evt Δt`` are the original event-level descriptive
    differential statistics.  ``wkΔ``/``wk naive t``/``NW t`` are the
    cluster-correct time-series statistics: each week first contributes
    one cross-sectional mean differential, then the weekly series is
    tested without and with Newey-West autocorrelation correction.
    """
    lines = [
        "| signal | h | n | mean ret | med ret | mean exc | med exc "
        "| exc std | hit% | raw t | Δexc | evt Δt | wkΔ | wk naive t "
        "| NW t | dir |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for sig, hs in sig_stats.items():
        max_n = max((hs[h]["n"] for h in hs), default=0)
        if max_n < min_n:
            continue
        for h in horizons:  # constant tuple — fixed report horizons.
            s = hs[h]
            d, dt = _diff(s, baseline[h])
            cl = _cluster(s)
            lines.append(
                f"| {sig} | {h}w | {s['n']} | {_pct(s['ret_mean'])} "
                f"| {_pct(s['ret_med'])} | {_pct(s['exc_mean'])} "
                f"| {_pct(s['exc_med'])} | {_pct_plain(s['exc_std'])} "
                f"| {_pct_plain(s['hit'], 1)} | {_num(s['t'])} "
                f"| {_pct(d)} | {_num(dt)} | {_pct(cl['mean'])} "
                f"| {_num(cl['naive_t'])} | {_num(cl['nw_t'])} "
                f"| {_dir_label(s, d)} |")
    return lines


def _edge_word(s: dict, b: dict, bar: float = EDGE_T_BAR) -> str:
    """Verdict phrase using Newey-West inference and the multiple-
    testing bar.  The word ``edge`` is deliberately reserved for
    differentials whose NW statistic clears ``bar`` in the same
    direction as the weekly mean differential."""
    if s["n"] < MIN_N_REPORT or np.isnan(s["exc_mean"]):
        return "inconclusive (thin n)"
    cl = _cluster(s)
    d = cl.get("mean", np.nan)
    nw = cl.get("nw_t", np.nan)
    lag = cl.get("lag", 0)
    if np.isnan(d) or np.isnan(nw):
        return "inconclusive (insufficient independent weekly observations)"
    stat = f"wkΔ={_pct(d)}, NW({int(lag)}) t={_num(nw)}"
    if d > 0 and nw >= bar:
        return f"LONG edge vs baseline — significant after NW + multiple-testing bar ({stat})"
    if d < 0 and nw <= -bar:
        return f"SHORT edge vs baseline — significant after NW + multiple-testing bar ({stat})"
    if d > 0 and nw >= CONVENTIONAL_T_BAR:
        return ("inconclusive-but-positive — survives NW at conventional "
                f"5% but not the multiple-testing bar ({stat})")
    if d < 0 and nw <= -CONVENTIONAL_T_BAR:
        return ("mild negative differential, not harvestable after costs "
                f"({stat})")
    return f"no edge confirmed vs baseline ({stat})"


def _horizon_rows(hs: Dict[int, dict], baseline: dict) -> list:
    """Flatten one signal's horizons with both event and cluster stats."""
    rows = []
    for h, s in hs.items():
        cl = _cluster(s)
        d_evt, dt_evt = _diff(s, baseline[h])
        rows.append({"h": h, "s": s, "cluster": cl,
                     "d_evt": d_evt, "dt_evt": dt_evt})
    return rows


def _best_scan_row(hs: Dict[int, dict], baseline: dict) -> dict:
    """Choose the strongest horizon by |NW t|; NaNs rank weakest."""
    rows = _horizon_rows(hs, baseline)
    def key(row):
        nw = row["cluster"].get("nw_t", np.nan)
        return abs(nw) if not np.isnan(nw) else -1.0
    return max(rows, key=key)


def _all_h_nw_text(hs: Dict[int, dict], baseline: dict) -> str:
    rows = sorted(_horizon_rows(hs, baseline), key=lambda r: r["h"])
    return ", ".join(f"{r['h']}w {_num(r['cluster']['nw_t'])}"
                     for r in rows)


def _scan_case(name: str, hs: Dict[int, dict], baseline: dict) -> str:
    """Compact all-horizon scan for one signal in a family verdict."""
    row = _best_scan_row(hs, baseline)
    h, s, cl = row["h"], row["s"], row["cluster"]
    lag = cl.get("lag", h)
    return (
        f"{name}: strongest scan {h}w — raw exc {_pct(s['exc_mean'])} "
        f"vs base {_pct(baseline[h]['exc_mean'])}, event Δ "
        f"{_pct(row['d_evt'])}, wkΔ {_pct(cl['mean'])} "
        f"(naive wk t={_num(cl['naive_t'])}, "
        f"NW({int(lag)}) t={_num(cl['nw_t'])}), n={s['n']}, hit "
        f"{_pct_plain(s['hit'],1)} → {_edge_word(s, baseline[h])}; "
        f"all-horizon NW t: {_all_h_nw_text(hs, baseline)}")


def _verdict_transitions(stats: dict, baseline: dict) -> str:
    parts = []
    # justified: 4-name constant — the canonical RRA cycle.
    for name in CYCLE_FOUR:
        parts.append(_scan_case(name, stats[name], baseline))
    flat = []
    for name, hs in stats.items():
        if name in CYCLE_FOUR:
            continue
        flat.extend((name, r) for r in _horizon_rows(hs, baseline)
                    if r["s"]["n"] >= MIN_N_REPORT
                    and not np.isnan(r["cluster"].get("nw_t", np.nan)))
    if flat:
        pos_name, pos = max(flat, key=lambda x: x[1]["cluster"]["nw_t"])
        neg_name, neg = min(flat, key=lambda x: x[1]["cluster"]["nw_t"])
        note = (
            "strongest positive non-cycle scan "
            f"{pos_name} {pos['h']}w: wkΔ {_pct(pos['cluster']['mean'])}, "
            f"NW t={_num(pos['cluster']['nw_t'])}; strongest negative "
            f"{neg_name} {neg['h']}w: wkΔ {_pct(neg['cluster']['mean'])}, "
            f"NW t={_num(neg['cluster']['nw_t'])}")
    else:
        note = "no non-cycle scans with sufficient observations"
    return ("**Directed quadrant transitions** — " + "; ".join(parts)
            + f". Outside the canonical cycle, {note}.")


def _verdict_simple(title: str, stats: dict, baseline: dict,
                    focus: Sequence[str]) -> str:
    parts = []
    # justified: small fixed focus list (2-4 named signals).
    for name in focus:
        parts.append(_scan_case(name, stats[name], baseline))
    return f"**{title}** — " + "; ".join(parts) + "."


def _weakening_family_verdict(trans: dict, res: dict,
                              lead_buckets: dict, baseline: dict) -> str:
    """Head-on verdict for the 13w WEAKENING-family positive candidates
    called out in Challenger C's rejection."""
    rows = [
        ("WEAKENING residence", res["WEAKENING"][13]),
        ("WEAKENING→WEAKENING", trans["WEAKENING→WEAKENING"][13]),
        ("WEAKENING→LEADING", trans["WEAKENING→LEADING"][13]),
        ("LEADING, lead_w 7+", lead_buckets["LEADING, lead_w 7+"][13]),
    ]
    parts = []
    for label, s in rows:  # small constant 4-row report list.
        cl = _cluster(s)
        d_evt, _ = _diff(s, baseline[13])
        parts.append(
            f"{label}: event Δ {_pct(d_evt)}, wkΔ {_pct(cl['mean'])}, "
            f"naive wk t={_num(cl['naive_t'])}, NW(13) t="
            f"{_num(cl['nw_t'])}, raw exc {_pct(s['exc_mean'])}, "
            f"n={s['n']} → {_edge_word(s, baseline[13])}")
    max_nw = max(_cluster(s).get("nw_t", np.nan) for _, s in rows)
    if max_nw < EDGE_T_BAR:
        collective = (
            "Collective verdict: these are genuine positive "
            "baseline-adjusted candidates rather than universe-drag "
            "artifacts, but none clears the NW + multiple-testing bar; "
            "they are inconclusive/positive candidates, not confirmed "
            "edge. More independent episodes and out-of-sample forward "
            "observation would be needed for confirmation.")
    else:
        collective = (
            "Collective verdict: at least one WEAKENING-family row "
            "clears the NW + multiple-testing bar.")
    return ("**WEAKENING-family 13w positive candidates (addressed "
            "head-on)** — " + "; ".join(parts) + ". " + collective)


def _period_text(h: int) -> str:
    return "1 week" if h == 1 else f"{h} weeks"


def _pnl_answer_line(label: str, s: dict, b: dict, h: int,
                     bar: float = EDGE_T_BAR,
                     composite: bool = False) -> str:
    """Answer in the user's explicit PnL-vs-SPY format, then add the
    baseline-adjusted read.  SPY's same-event mean is backed out as
    mean absolute return minus mean excess return (identical event set)."""
    spy_same = s["ret_mean"] - s["exc_mean"]
    d_evt, _ = _diff(s, b)
    cl = _cluster(s)
    lag = cl.get("lag", h)
    if composite:
        stat_txt = (f"naive wk t={_num(cl['naive_t'])}, "
                    + _composite_inference_text(cl))
        verdict = _composite_edge_word(s, b, bar)
    else:
        stat_txt = (f"naive wk t={_num(cl['naive_t'])}, "
                    f"NW({int(lag)}) t={_num(cl['nw_t'])}")
        verdict = _edge_word(s, b, bar)
    return (
        f"- **{label}, {h}w:** PnL of {_pct(s['ret_mean'])} in "
        f"{_period_text(h)} vs {_pct(spy_same)} in same period holding "
        f"SPY (raw excess {_pct(s['exc_mean'])}). Baseline-adjusted: "
        f"random-universe baseline excess {_pct(b['exc_mean'])}, event "
        f"differential {_pct(d_evt)}, weekly-cluster differential "
        f"{_pct(cl['mean'])} ({stat_txt}) → "
        f"{verdict}.")


def _scan_all_rows(fams: dict, baseline: dict, horizons=HORIZONS,
                   min_n: int = MIN_N_REPORT) -> list:
    """Every signal x horizon row with finite NW inference, tagged by
    family.  This is the all-horizon scan C required; no horizon is
    privileged in the overall verdict."""
    rows = []
    for fam, sigs in fams.items():
        for sig, hs in sigs.items():
            for h in horizons:  # constant tuple — fixed report horizons.
                if h not in hs:
                    continue
                s = hs[h]
                cl = _cluster(s)
                nw = cl.get("nw_t", np.nan)
                if s["n"] < min_n or np.isnan(nw):
                    continue
                d_evt, dt_evt = _diff(s, baseline[h])
                rows.append({"family": fam, "signal": sig, "h": h,
                             "s": s, "cluster": cl, "d_evt": d_evt,
                             "dt_evt": dt_evt,
                             "label": f"{fam}/{sig} {h}w"})
    return rows


def _scan_row_text(row: dict) -> str:
    cl = row["cluster"]
    s = row["s"]
    return (f"`{row['label']}` wkΔ {_pct(cl['mean'])} "
            f"(NW t={_num(cl['nw_t'])}, naive wk t="
            f"{_num(cl['naive_t'])}, evt Δ={_pct(row['d_evt'])}, "
            f"n={s['n']}, raw exc {_pct(s['exc_mean'])})")


def _overall_scan_text(rows: list) -> list:
    if not rows:
        return ["**Overall all-horizon scan** — no rows with sufficient "
                "observations.", ""]
    positives = sorted((r for r in rows if r["cluster"]["mean"] > 0),
                       key=lambda r: r["cluster"]["nw_t"], reverse=True)
    negatives = sorted((r for r in rows if r["cluster"]["mean"] < 0),
                       key=lambda r: r["cluster"]["nw_t"])
    pos_txt = "; ".join(_scan_row_text(r) for r in positives[:3])
    neg_txt = "; ".join(_scan_row_text(r) for r in negatives[:3])
    confirmed = [r for r in rows
                 if abs(r["cluster"]["nw_t"]) >= EDGE_T_BAR]
    if confirmed:
        bottom = (f"{len(confirmed)} scan rows clear the |NW t|≥"
                  f"{EDGE_T_BAR:.1f} multiple-testing bar.")
    else:
        bottom = (f"No scan row clears the |NW t|≥{EDGE_T_BAR:.1f} "
                  "multiple-testing bar; positive WEAKENING-family rows "
                  "are therefore candidates, not confirmed edge.")
    return [
        "**Overall all-horizon scan** — strongest positive differentials: "
        + pos_txt + ". Strongest negative differentials: " + neg_txt
        + ". " + bottom,
        "",
    ]


# ------------------------------------------------------------------
# RRG-EDGE-T2 composite report rendering
# ------------------------------------------------------------------


def _composite_stats_table(sig_stats: Dict[str, Dict[int, dict]],
                           baseline: dict, horizons=HORIZONS,
                           weekly_dir: bool = False) -> list:
    """Markdown rows for composite signals, with explicit low-power flags.

    ``NW contig`` is the original compressed-event-week statistic;
    ``NW gap pair`` / ``NW gap cons`` are exact-calendar sensitivities.
    They are tabled for every composite row so sparse rows cannot rely on
    the contiguous approximation by omission.
    """
    lines = [
        "| signal | h | n | power | mean ret | med ret | mean exc | med exc "
        "| hit% | raw t | Δexc | evt Δt | wkΔ | wk naive t | NW contig t "
        "| NW gap pair t | NW gap cons t | event wks | cal cov | dir |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---"
        "|---|---|---|---|",
    ]
    for sig, hs in sig_stats.items():
        for h in horizons:  # constant tuple — fixed report horizons.
            s = hs[h]
            d, dt = _diff(s, baseline[h])
            cl = _cluster(s)
            power = "LOW-POWER" if s["n"] < LOW_POWER_N else "ok"
            direction = _dir_label(s, cl.get("mean", np.nan)) \
                if weekly_dir else _dir_label(s, d)
            lines.append(
                f"| {sig} | {h}w | {s['n']} | {power} "
                f"| {_pct(s['ret_mean'])} | {_pct(s['ret_med'])} "
                f"| {_pct(s['exc_mean'])} | {_pct(s['exc_med'])} "
                f"| {_pct_plain(s['hit'], 1)} | {_num(s['t'])} "
                f"| {_pct(d)} | {_num(dt)} | {_pct(cl['mean'])} "
                f"| {_num(cl['naive_t'])} | {_num(cl['nw_t'])} "
                f"| {_num(cl.get('pair_nw_t'))} "
                f"| {_num(cl.get('conservative_nw_t'))} "
                f"| {cl.get('n_weeks', 0)}/{cl.get('calendar_weeks', 0)} "
                f"| {_pct_plain(cl.get('coverage'), 1)} "
                f"| {direction} |")
    return lines


def _is_sparse_cluster(cl: dict) -> bool:
    """Whether exact-calendar gap-aware NW is the inferential statistic."""
    cov = cl.get("coverage", 1.0)
    return (not np.isnan(cov)) and cov < SPARSE_COVERAGE_THRESHOLD


def _effective_composite_nw(cl: dict) -> float:
    """NW statistic used in composite verdict wording.

    Sparse-event rows (<30% calendar coverage) use the pair-normalized
    exact-calendar statistic as primary evidence; denser rows use the
    contiguous statistic.  The conservative exact-calendar variant remains
    tabled as a sensitivity for every row.
    """
    if _is_sparse_cluster(cl):
        gap_t = cl.get("pair_nw_t", np.nan)
        if not np.isnan(gap_t):
            return gap_t
    return cl.get("nw_t", np.nan)


def _composite_inference_text(cl: dict) -> str:
    """Compact contiguous + exact-calendar statistic text."""
    event_txt = (f"event-weeks {cl.get('n_weeks', 0)}/"
                 f"{cl.get('calendar_weeks', 0)} "
                 f"({_pct_plain(cl.get('coverage'), 1)} of calendar)")
    return (f"contiguous NW t={_num(cl.get('nw_t'))}, gap-aware NW "
            f"t={_num(cl.get('pair_nw_t'))} pair-normalized / "
            f"{_num(cl.get('conservative_nw_t'))} conservative; "
            + event_txt)


def _composite_edge_word(s: dict, b: dict, bar: float = COMPOSITE_EDGE_T_BAR) -> str:
    """Composite verdict phrase using gap-aware inference on sparse rows.

    This intentionally differs from the denser T1 signal catalogue: when a
    composite occupies only a small fraction of the calendar, a contiguous
    NW lag is not a lag in calendar weeks.  A contiguously significant row
    whose exact-calendar statistic falls back below the strict bar is a
    candidate with fragile sparse-event inference, never an affirmed edge.
    """
    if s["n"] < MIN_N_REPORT or np.isnan(s["exc_mean"]):
        return "inconclusive (thin n)"
    cl = _cluster(s)
    d = cl.get("mean", np.nan)
    contiguous_nw = cl.get("nw_t", np.nan)
    nw = _effective_composite_nw(cl)
    lag = cl.get("lag", 0)
    if np.isnan(d) or np.isnan(nw):
        return "inconclusive (insufficient independent weekly observations)"
    stat = (f"wkΔ={_pct(d)}, " + _composite_inference_text(cl))
    sparse = _is_sparse_cluster(cl)
    contiguous_clears = ((d > 0 and contiguous_nw >= bar) or
                         (d < 0 and contiguous_nw <= -bar))
    effective_clears = ((d > 0 and nw >= bar) or
                        (d < 0 and nw <= -bar))
    if sparse and contiguous_clears and not effective_clears:
        direction = "positive" if d > 0 else "negative"
        return (f"large {direction} candidate with fragile/inconclusive "
                "sparse-event inference — the contiguous NW statistic "
                "compresses missing calendar weeks and does not establish "
                f"an edge after exact-calendar sensitivity ({stat})")
    if d > 0 and nw >= bar:
        return (f"LONG edge vs baseline — significant after NW + "
                f"multiple-testing bar ({stat})")
    if d < 0 and nw <= -bar:
        return (f"SHORT edge vs baseline — significant after NW + "
                f"multiple-testing bar ({stat})")
    if d > 0 and nw >= CONVENTIONAL_T_BAR:
        return ("inconclusive-but-positive — survives NW at conventional "
                f"5% but not the multiple-testing bar ({stat})")
    if d < 0 and nw <= -CONVENTIONAL_T_BAR:
        return ("mild negative differential, not harvestable after costs "
                f"({stat})")
    return f"no edge confirmed vs baseline ({stat})"


def _decision_row(hs: Dict[int, dict], baseline: dict,
                  bar: float = COMPOSITE_EDGE_T_BAR) -> dict:
    """Choose the decision horizon without hiding significant negatives.

    Positive confirmed rows are most relevant to the long hypothesis and
    therefore win first.  If none exist, a statistically significant negative
    row must still be surfaced (especially for the golden-cross control);
    otherwise use the strongest absolute NW reading.  Horizon detail for all
    three horizons is always printed next to the verdict, so this is a
    presentation choice rather than evidence suppression.
    """
    rows = [r for r in _horizon_rows(hs, baseline)
            if not np.isnan(_effective_composite_nw(r["cluster"]))]
    if not rows:
        rows = _horizon_rows(hs, baseline)
    pos_confirmed = [r for r in rows
                     if r["cluster"].get("mean", 0) > 0
                     and _effective_composite_nw(r["cluster"]) >= bar]
    if pos_confirmed:
        return max(pos_confirmed,
                   key=lambda r: _effective_composite_nw(r["cluster"]))
    neg_confirmed = [r for r in rows
                     if r["cluster"].get("mean", 0) < 0
                     and _effective_composite_nw(r["cluster"]) <= -bar]
    if neg_confirmed:
        return min(neg_confirmed,
                   key=lambda r: _effective_composite_nw(r["cluster"]))
    pos_conventional = [r for r in rows
                        if r["cluster"].get("mean", 0) > 0
                        and _effective_composite_nw(r["cluster"]) >=
                        CONVENTIONAL_T_BAR]
    if pos_conventional:
        return max(pos_conventional,
                   key=lambda r: _effective_composite_nw(r["cluster"]))
    return max(rows,
               key=lambda r: abs(_effective_composite_nw(r["cluster"]))
               if not np.isnan(_effective_composite_nw(r["cluster"]))
               else -1.0)


def _composite_verdict_line(sig: str, hs: Dict[int, dict],
                            baseline: dict,
                            bar: float = COMPOSITE_EDGE_T_BAR) -> str:
    """One all-horizon verdict line for a pre-registered composite."""
    row = _decision_row(hs, baseline, bar)
    verdict = _composite_edge_word(row["s"], baseline[row["h"]], bar)
    details = []
    for r in sorted(_horizon_rows(hs, baseline), key=lambda x: x["h"]):
        cl = r["cluster"]
        low = " LOW-POWER" if r["s"]["n"] < LOW_POWER_N else ""
        details.append(
            f"{r['h']}w: n={r['s']['n']}{low}, wkΔ {_pct(cl['mean'])}, "
            f"contig NW t={_num(cl['nw_t'])}, gap NW "
            f"{_num(cl.get('pair_nw_t'))}/"
            f"{_num(cl.get('conservative_nw_t'))}, cov "
            f"{_pct_plain(cl.get('coverage'), 1)}")
    return (f"- **{sig}** — decision scan {row['h']}w; "
            f"{verdict}. " + "; ".join(details) + ".")


def _wk_mean(hs: Dict[int, dict], h: int) -> float:
    return _cluster(hs[h]).get("mean", np.nan)


def _overall_composite_verdict(fams: dict, baseline: dict,
                               horizons=HORIZONS,
                               direct_contrasts: Optional[dict] = None) -> str:
    """Data-driven but pre-specified verdict logic for the hypothesis.

    ``edge`` requires BOTH (a) a positive headline thrust row clearing the
    strict NW+multiple-testing bar and (b) thrust entries beating the
    bottom-50% drift control in at least two horizons.  Positive rows that
    are only conventionally significant, or that fail the attribution
    contrast, are inconclusive-positive rather than edge.
    """
    headline = fams["LAGGING→IMPROVING headline composites"]
    decomp = fams["LAGGING→IMPROVING velocity decomposition"]
    top_names = [
        "LAGGING→IMPROVING × NE × velocity top-50% pooled",
        "LAGGING→IMPROVING × NE × velocity top-25% pooled",
        "LAGGING→IMPROVING × NE × velocity top-10% pooled",
    ]
    bottom_name = ("LAGGING→IMPROVING × NE × velocity bottom-50% pooled "
                   "(negative control)")
    rows = []
    for name in top_names:
        rows.extend(_horizon_rows(headline[name], baseline))
    finite_rows = [r for r in rows
                   if not np.isnan(_effective_composite_nw(r["cluster"]))]
    pos_rows = [r for r in finite_rows if r["cluster"].get("mean", 0) > 0]
    confirmed = [r for r in pos_rows
                 if _effective_composite_nw(r["cluster"]) >=
                 COMPOSITE_EDGE_T_BAR]
    conventional = [r for r in pos_rows
                    if _effective_composite_nw(r["cluster"]) >=
                    CONVENTIONAL_T_BAR]
    best_pos = max(pos_rows, key=lambda r: _effective_composite_nw(r["cluster"]),
                   default=None)

    contrast_hits = 0
    contrast_total = 0
    mono_hits = 0
    mono_total = 0
    low_name = "LAGGING→IMPROVING velocity tercile low (all headings)"
    mid_name = "LAGGING→IMPROVING velocity tercile mid (all headings)"
    high_name = "LAGGING→IMPROVING velocity tercile high (all headings)"
    top50_name = top_names[0]
    for h in horizons:  # constant tuple — fixed report horizons.
        if direct_contrasts and "top-50%" in direct_contrasts:
            contrast_mean = direct_contrasts["top-50%"][h].get("mean", np.nan)
            if not np.isnan(contrast_mean):
                contrast_total += 1
                contrast_hits += int(contrast_mean > 0)
        else:
            a = _wk_mean(headline[top50_name], h)
            b = _wk_mean(decomp[bottom_name], h)
            if not np.isnan(a) and not np.isnan(b):
                contrast_total += 1
                contrast_hits += int(a > b)
        lo = _wk_mean(decomp[low_name], h)
        mid = _wk_mean(decomp[mid_name], h)
        hi = _wk_mean(decomp[high_name], h)
        if not any(np.isnan(x) for x in (lo, mid, hi)):
            mono_total += 1
            mono_hits += int(hi > mid > lo)

    if best_pos is None:
        best_txt = "no finite positive headline scan"
    else:
        best_txt = (f"best positive headline scan {best_pos['h']}w: "
                    f"wkΔ {_pct(best_pos['cluster']['mean'])}, "
                    f"effective NW t="
                    f"{_num(_effective_composite_nw(best_pos['cluster']))}, "
                    f"n={best_pos['s']['n']}")
    attr_txt = (f"paired direct thrust-minus-drift contrast (top-50% minus "
                f"bottom-50%) is positive in "
                f"{contrast_hits}/{contrast_total} horizons; strict "
                f"low<mid<high tercile monotonicity in "
                f"{mono_hits}/{mono_total} horizons")

    if confirmed and contrast_hits >= 2:
        return ("**EDGE (within this pre-registered study):** the "
                "early-rotation-with-thrust hypothesis survives the strict "
                f"bar and passes the thrust-vs-drift attribution contrast — "
                f"{best_txt}; {attr_txt}. This is still in-sample evidence, "
                "not yet a production-trading endorsement.")
    if confirmed:
        return ("**INCONCLUSIVE-POSITIVE:** at least one headline thrust "
                "row clears the strict statistical bar, but the thrust-vs-"
                "drift attribution contrast is too weak to attribute the "
                f"effect to velocity — {best_txt}; {attr_txt}. Confirmation "
                "would require the high-velocity rows to beat the bottom-50% "
                "control consistently out of sample.")
    if conventional and contrast_hits >= 1:
        return ("**INCONCLUSIVE-POSITIVE:** the point estimates favor "
                "thrust entries, but no headline row clears the strict "
                f"|NW t|≥{COMPOSITE_EDGE_T_BAR:.1f} multiple-testing bar — "
                f"{best_txt}; {attr_txt}. Confirmation would require more "
                "independent LAGGING→IMPROVING episodes, preservation of "
                "the sign/magnitude out of sample, and a clean high-vs-low "
                "velocity separation after costs.")
    nonpositive = all(r["cluster"].get("mean", 0) <= 0
                      for r in finite_rows) if finite_rows else False
    if nonpositive or (not conventional and contrast_hits <= 1):
        return ("**DEAD as framed:** the headline NE/high-velocity "
                "composite shows no conventionally significant positive "
                "baseline-adjusted performance and fails the thrust-vs-drift "
                "attribution contrast — the bottom-velocity control is not "
                f"beaten consistently — {best_txt}; {attr_txt}. The plain "
                "transition's lack of edge is not rescued by thrust "
                "conditioning; if anything, high velocity selects the weaker "
                "late/thrust-heavy part of the rotation in this sample.")
    if contrast_hits == 0:
        return ("**DEAD as framed:** the bottom-velocity drift control is "
                "not beaten anywhere, so velocity conditioning fails the "
                f"negative-control test — {best_txt}; {attr_txt}.")
    return ("**INCONCLUSIVE:** the evidence is mixed or too sparse — "
            f"{best_txt}; {attr_txt}. Nothing here clears the strict "
            "multiple-testing bar.")


def _quantile_text(qs: dict) -> str:
    return (f"q50={_num(qs.get(0.5), 3)}, q75={_num(qs.get(0.75), 3)}, "
            f"q90={_num(qs.get(0.9), 3)}, "
            f"q33={_num(qs.get(1.0 / 3.0), 3)}, "
            f"q67={_num(qs.get(2.0 / 3.0), 3)}")


def _direct_contrast_table(contrasts: dict, horizons=HORIZONS) -> list:
    """Markdown table for paired high-thrust-minus-bottom-50% contrasts."""
    lines = [
        "| contrast | h | shared wks | cal cov | mean weekly contrast "
        "| contiguous NW t | gap-aware pair NW t | gap-aware cons NW t |",
        "|---|---|---|---|---|---|---|---|",
    ]
    # .items() is an exempt mapping iteration: exactly three fixed thrust
    # labels, not a data-cell loop.
    for label, hs in contrasts.items():
        for h in horizons:  # constant tuple — fixed report horizons.
            c = hs[h]
            lines.append(
                f"| {label} minus bottom-50% | {h}w | "
                f"{c.get('shared_weeks', 0)}/{c.get('calendar_weeks', 0)} "
                f"| {_pct_plain(c.get('coverage'), 1)} "
                f"| {_pct(c.get('mean'))} | {_num(c.get('nw_t'))} "
                f"| {_num(c.get('pair_nw_t'))} "
                f"| {_num(c.get('conservative_nw_t'))} |")
    return lines


def render_composites_report(frames: dict, study: dict,
                             universe: Sequence[str],
                             horizons=HORIZONS) -> str:
    """Render the RRG-EDGE-T2 composite-signal efficacy report."""
    baseline, fams, meta = study["baseline"], study["families"], study["meta"]
    direct_contrasts = study.get("direct_contrasts", {})
    d = frames["dates"]
    n_pool = int(baseline_mask(frames).to_numpy().sum())
    scan_rows = _scan_all_rows(fams, baseline, horizons)
    headline = fams["LAGGING→IMPROVING headline composites"]
    controls = fams["IMPROVING→LEADING golden-cross controls"]
    decomp = fams["LAGGING→IMPROVING velocity decomposition"]

    top25 = "LAGGING→IMPROVING × NE × velocity top-25% pooled"
    top50 = "LAGGING→IMPROVING × NE × velocity top-50% pooled"
    top10 = "LAGGING→IMPROVING × NE × velocity top-10% pooled"
    ctrl25 = "IMPROVING→LEADING × NE × velocity top-25% pooled"
    ctrl50 = "IMPROVING→LEADING × NE × velocity top-50% pooled"
    ctrl10 = "IMPROVING→LEADING × NE × velocity top-10% pooled"

    def ctrl13txt(name):
        s = controls[name][13]
        cl = _cluster(s)
        return (f"{name.split('velocity ')[-1].replace(' pooled', '')}: "
                f"wkΔ {_pct(cl['mean'])}, contiguous NW "
                f"t={_num(cl['nw_t'])}, gap-aware NW "
                f"t={_num(cl.get('pair_nw_t'))}/"
                f"{_num(cl.get('conservative_nw_t'))}, n={s['n']}, "
                f"event-weeks {cl.get('n_weeks', 0)}/"
                f"{cl.get('calendar_weeks', 0)}")

    ctrl10_13 = _cluster(controls[ctrl10][13])
    golden_control_read = (
        "**Golden-cross control read:** conditioning on NE+velocity does "
        "not rescue IMPROVING→LEADING. At 13w the control differentials "
        "are negative throughout — " + "; ".join(
            ctrl13txt(x) for x in (ctrl50, ctrl25, ctrl10)) +
        ". The top-10% control is a **large negative candidate with "
        "fragile/inconclusive sparse-event inference**: its contiguous "
        f"NW t={_num(ctrl10_13['nw_t'])} compresses missing calendar "
        "weeks, while exact-calendar gap-aware NW is only "
        f"{_num(ctrl10_13.get('pair_nw_t'))} pair-normalized / "
        f"{_num(ctrl10_13.get('conservative_nw_t'))} conservative — "
        f"below the |NW t|≥{COMPOSITE_EDGE_T_BAR:.1f} bar. It is evidence "
        "AGAINST thrust-conditioned golden-cross buying, not evidence for "
        "the early-rotation hypothesis, and it is not a confirmed "
        "short-side result.")

    effective_rows = []
    for row in scan_rows:
        eff = _effective_composite_nw(row["cluster"])
        if not np.isnan(eff):
            effective_rows.append((row, eff))
    clearing_rows = [(r, eff) for r, eff in effective_rows
                     if abs(eff) >= COMPOSITE_EDGE_T_BAR]
    max_eff = max((abs(eff) for _, eff in effective_rows), default=np.nan)
    contrast_stats = []
    # .items() is an exempt mapping iteration over exactly three fixed
    # thrust labels x three fixed horizons.
    for label, hs in direct_contrasts.items():
        for h in horizons:  # constant tuple — fixed report horizons.
            c = hs[h]
            eff = _effective_composite_nw(c)
            if not np.isnan(eff):
                contrast_stats.append((label, h, eff))
    clearing_contrasts = [x for x in contrast_stats
                          if abs(x[2]) >= COMPOSITE_EDGE_T_BAR]
    max_contrast_eff = max((abs(x[2]) for x in contrast_stats),
                           default=np.nan)
    if clearing_rows:
        multiple_testing_read = (
            f"**Multiple-testing outcome:** {len(clearing_rows)} "
            "pre-registered composite rows clear the strict bar after "
            "sparse-row exact-calendar inference.")
    else:
        multiple_testing_read = (
            "**Multiple-testing outcome:** after exact-calendar gap-aware "
            "inference on sparse rows (<30% calendar coverage), **no "
            "pre-registered composite row clears the strict "
            f"|NW t|≥{COMPOSITE_EDGE_T_BAR:.1f} bar in either direction** "
            f"(maximum |effective NW t|={_num(max_eff)}).")
    if not clearing_contrasts:
        multiple_testing_read += (
            " The paired thrust-minus-drift contrasts also remain below "
            f"the bar (maximum |effective NW t|={_num(max_contrast_eff)}).")

    summary_lines = [
        "## Summary answer — headline composites in PnL-vs-SPY format",
        "",
        _pnl_answer_line("early rotation LAGGING→IMPROVING × NE × velocity top-25%",
                         headline[top25][4], baseline[4], 4,
                         COMPOSITE_EDGE_T_BAR, composite=True),
        _pnl_answer_line("early rotation LAGGING→IMPROVING × NE × velocity top-50%",
                         headline[top50][4], baseline[4], 4,
                         COMPOSITE_EDGE_T_BAR, composite=True),
        _pnl_answer_line("early rotation LAGGING→IMPROVING × NE × velocity top-10%",
                         headline[top10][4], baseline[4], 4,
                         COMPOSITE_EDGE_T_BAR, composite=True),
        _pnl_answer_line("golden-cross control IMPROVING→LEADING × NE × velocity top-25%",
                         controls[ctrl25][4], baseline[4], 4,
                         COMPOSITE_EDGE_T_BAR, composite=True),
        "",
        "## Overall verdict on the early-rotation-with-thrust hypothesis",
        "",
        _overall_composite_verdict(fams, baseline, horizons,
                                   direct_contrasts),
        "",
        multiple_testing_read,
        "",
        golden_control_read,
        "",
    ]

    li_meta = meta["LAGGING→IMPROVING"]
    il_meta = meta["IMPROVING→LEADING"]

    L = [
        "# RRA Composite-Signal Efficacy — early rotation with thrust",
        "",
        f"Generated by `scripts/rra_signal_study.py --composites` "
        f"(RRG-EDGE-T2). Universe: {len(universe)} ETFs. Metric index: "
        f"{d.min().date()} → {d.max().date()} ({len(d)} weekly dates). "
        f"Pool: {n_pool:,} valid ticker-weeks. Horizons: 1/4/13 weeks.",
        "",
    ] + summary_lines + [
        "## Pre-registered hypothesis family and exact definitions",
        "",
        "The user hypothesis is that crossing **LAGGING→IMPROVING with "
        "↗/NE heading AND high velocity** is an early-rotation buy signal. "
        "Mechanically, a LAGGING→IMPROVING cross means momentum is improving "
        "(`dm>0`), but relative strength can still fall (`dr<0`); requiring "
        "heading NE means both axes improve, and velocity measures thrust.",
        "",
        "The family is deliberately small and pre-registered: **15 composite "
        "constructs** (45 horizon-specific rows before low-power filtering):",
        "",
        "1. LAGGING→IMPROVING × NE × velocity top-50%/top-25%/top-10%, "
        "using pooled quantile breakpoints.",
        "2. The same three composites for IMPROVING→LEADING as "
        "golden-cross controls.",
        "3. Velocity-tercile split of the plain LAGGING→IMPROVING "
        "transition (all headings).",
        "4. Negative control: LAGGING→IMPROVING × NE × bottom-50% velocity.",
        "5. Attribution/context rows: LAGGING→IMPROVING × NE with no "
        "velocity filter, and LAGGING→IMPROVING × top-50% velocity with "
        "no heading filter.",
        "6. Cross-sectional alternative: the same LAGGING→IMPROVING × NE "
        "top-50/25/10% rows, but high velocity is determined by within-week "
        "percentile rank across all metric-valid universe tickers.",
        "",
        "**Pooled quantile definition (primary):** velocity is measured at "
        "the event week. For each transition type separately, collect the "
        "velocities at all events of that transition across all tickers and "
        "all weeks, compute pooled quantiles once, then select events whose "
        "event-week velocity is above the relevant quantile. Thus the "
        "LAGGING→IMPROVING rows use the pooled velocity distribution at all "
        "LAGGING→IMPROVING events; the IMPROVING→LEADING controls use the "
        "same construction over all IMPROVING→LEADING events, preserving "
        "the quantile meanings inside each transition family.",
        "",
        f"- LAGGING→IMPROVING base events: "
        f"{li_meta['transition_events']:,}; finite-velocity events: "
        f"{li_meta['velocity_events']:,}; pooled breakpoints "
        f"({_quantile_text(li_meta['pooled_quantiles'])}) in RRG units/week.",
        f"- IMPROVING→LEADING base events: "
        f"{il_meta['transition_events']:,}; finite-velocity events: "
        f"{il_meta['velocity_events']:,}; pooled breakpoints "
        f"({_quantile_text(il_meta['pooled_quantiles'])}).",
        f"- Cross-sectional alternative: {meta['cross_sectional_definition']}.",
        "",
        "**Inference:** exactly the same base machinery as RRG-EDGE-T1 — "
        "weekly cross-sectional mean signal-minus-baseline differentials, "
        "then Newey-West t statistics with lag equal to the horizon. This "
        "revision tables **both** the original contiguous-event-week NW "
        "statistic and exact-calendar gap-aware NW statistics for every "
        "composite row. The gap-aware calculation forms each autocovariance "
        "only from observation pairs exactly that many calendar weeks apart; "
        "the primary sparse-row sensitivity divides by the number of valid "
        "pairs (pair-normalized), and the conservative sensitivity divides "
        "by total observed event-weeks `n`. Inferential wording uses the "
        "pair-normalized gap-aware statistic whenever event-week coverage "
        f"is <{SPARSE_COVERAGE_THRESHOLD:.0%} of the metric calendar; "
        "denser rows use the contiguous statistic. The multiple-testing "
        "bar used here is **|NW t|≥"
        f"{COMPOSITE_EDGE_T_BAR:.1f}** (strict end of the requested "
        "~3.0-3.3 range for this small family; 15 constructs × 3 horizons "
        "= 45 inferable cells). Rows with n<100 events are explicitly "
        "marked LOW-POWER and must not be over-interpreted. Inferable rows "
        f"with n≥20 in this run: {len(scan_rows)}.",
        "",
        "## Baseline (all valid ticker-weeks)",
        "",
        "| h | n | mean ret | med ret | mean exc | med exc | exc std "
        "| hit% | t |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for h in horizons:  # constant tuple — fixed report horizons.
        s = baseline[h]
        L.append(
            f"| {h}w | {s['n']} | {_pct(s['ret_mean'])} "
            f"| {_pct(s['ret_med'])} | {_pct(s['exc_mean'])} "
            f"| {_pct(s['exc_med'])} | {_pct_plain(s['exc_std'])} "
            f"| {_pct_plain(s['hit'], 1)} | {_num(s['t'])} |")

    L += [
        "",
        "## Results — LAGGING→IMPROVING headline composites",
        "",
        "Pooled rows use the full-sample pooled event-velocity quantiles; "
        "cross-sectional rows use the contemporaneous universe velocity "
        "rank described above.",
        "",
    ]
    L += _composite_stats_table(headline, baseline, horizons)
    L += [
        "",
        "## Results — IMPROVING→LEADING golden-cross controls",
        "",
    ]
    L += _composite_stats_table(controls, baseline, horizons)
    L += [
        "",
        "## Results — velocity decomposition, attribution, and controls",
        "",
    ]
    L += _composite_stats_table(decomp, baseline, horizons)

    L += [
        "",
        "## Direct thrust-vs-drift contrasts",
        "",
        "These rows pair only weeks where BOTH the high-thrust mask and the "
        "bottom-50% drift control have observations, then subtract the two "
        "weekly baseline-adjusted differential series. Because the same-week "
        "baseline cancels, the mean is the direct cross-sectional high-"
        "thrust-minus-low-thrust contrast. Positive values support thrust; "
        "negative values mean thrust underperformed drift directly. These "
        "are attribution diagnostics, not additional independent hypotheses.",
        "",
    ]
    L += _direct_contrast_table(direct_contrasts, horizons)

    L += [
        "",
        "## Verdicts per composite",
        "",
    ]
    for fam in (headline, controls, decomp):
        for sig, hs in fam.items():
            L.append(_composite_verdict_line(sig, hs, baseline))

    L += [
        "",
        "## Interpretation notes and honest caveats",
        "",
        "- **Small-n warning:** the top-10% composites are expected to be "
        "sparse. Any n<100 row is LOW-POWER even before considering "
        "clustering; do not read a large mean or t-statistic on such a row "
        "as confirmation.",
        "- **Multiple testing:** although this is a small pre-registered "
        "family, 15 constructs × 3 horizons still create 45 cells. The "
        f"report uses |NW t|≥{COMPOSITE_EDGE_T_BAR:.1f}; conventional "
        "|t|≈2 is only a candidate.",
        "- **Clustering carry-over:** event overlap, same-week cross-asset "
        "correlation, and autocorrelated overlapping returns are only "
        "partially corrected by weekly aggregation + Newey-West.",
        "- **Sparse-event NW is fragile:** weeks with no events are absent "
        "from a signal's weekly series, so the contiguous NW statistic "
        "compresses calendar gaps. Exact-calendar gap-aware statistics are "
        "therefore tabled for every row; verdict wording uses the "
        "pair-normalized gap-aware statistic whenever coverage is below "
        f"{SPARSE_COVERAGE_THRESHOLD:.0%} of the calendar. The conservative "
        "`/n` sensitivity is also shown because pair-normalization can be "
        "unstable when few exact-distance pairs exist.",
        "- **Pooled quantiles are full-sample conditioning:** the primary "
        "pooled thresholds are computed using events across the whole "
        "2012→2026 sample. They answer the research question as posed, but "
        "they are not point-in-time tradable thresholds. The cross-sectional "
        "rows are closer to information available at the event close. "
        "Challenger sensitivity using expanding-past-event quantiles left "
        "the key economics essentially unchanged, so this look-ahead does "
        "not rescue the thrust hypothesis.",
        "- **Attribution is not proof of causality:** the NE-only and "
        "velocity-only context rows help separate ingredients, but "
        "selection into high-thrust rotations may still proxy for broader "
        "market states or sectors.",
        "- **Execution/costs:** signal at Friday close, return from that "
        "close; no transaction costs. A small positive mean differential "
        "can be consumed by turnover and slippage.",
        "",
    ]
    return "\n".join(L)


# ------------------------------------------------------------------
# RRG-EDGE-T3 fade report rendering
# ------------------------------------------------------------------


def _fade_cost_table() -> dict:
    """Representative round-trip short cost as a fraction of notional.

    Engine cost model: IBKR Pro Fixed $0.005/share (min $1/order, cap 1%
    of trade value) + 5 bps slippage per side + 50 bps/year borrow.  The
    commission percentage depends on share price/ticket size.  The table
    uses a $100 share and a ticket large enough that the $1 minimum does
    not bind (about $20k/order); the report discloses that approximation.
    """
    commission_bps_side = 0.005 / 100.0 * 1e4
    roundtrip_txn = 2.0 * (5.0 + commission_bps_side) / 1e4
    out = {}
    for h in HORIZONS:  # constant tuple — fixed report horizons.
        borrow = 50.0 / 1e4 * (7.0 * h / 365.0)
        out[h] = {"txn": roundtrip_txn, "borrow": borrow,
                  "total": roundtrip_txn + borrow}
    return out


def _fade_row_scan(fams: dict, baseline: dict, horizons=HORIZONS) -> list:
    """All fade rows with effective gap-aware/contiguous NW inference."""
    rows = []
    for fam, sigs in fams.items():
        for sig, hs in sigs.items():
            for h in horizons:  # constant tuple — fixed report horizons.
                s = hs[h]
                cl = _cluster(s)
                eff = _effective_composite_nw(cl)
                if s["n"] < 1:
                    continue
                rows.append({"family": fam, "signal": sig, "h": h,
                             "s": s, "cluster": cl, "effective_nw": eff,
                             "label": f"{fam}/{sig} {h}w"})
    return rows


def _fade_row_text(row: dict) -> str:
    cl = row["cluster"]
    return (f"`{row['label']}` wkΔ {_pct(cl['mean'])}, effective NW "
            f"t={_num(row['effective_nw'])}, n={row['s']['n']}, coverage "
            f"{_pct_plain(cl.get('coverage'), 1)}")


def _fade_verdict_line(sig: str, hs: Dict[int, dict], baseline: dict,
                       bar: float = FADE_EDGE_T_BAR) -> str:
    """Composite verdict plus the explicit sign-flipped short statistic."""
    row = _decision_row(hs, baseline, bar)
    verdict = _composite_edge_word(row["s"], baseline[row["h"]], bar)
    details = []
    for r in sorted(_horizon_rows(hs, baseline), key=lambda x: x["h"]):
        cl = r["cluster"]
        eff = _effective_composite_nw(cl)
        low = " LOW-POWER" if r["s"]["n"] < LOW_POWER_N else ""
        details.append(
            f"{r['h']}w: n={r['s']['n']}{low}, wkΔ {_pct(cl['mean'])}, "
            f"contig NW t={_num(cl['nw_t'])}, gap NW "
            f"{_num(cl.get('pair_nw_t'))}/"
            f"{_num(cl.get('conservative_nw_t'))}, cov "
            f"{_pct_plain(cl.get('coverage'), 1)}, short decision "
            f"mean {_pct(-cl['mean'])}/short t {_num(-eff) if not np.isnan(eff) else '—'}")
    return (f"- **{sig}** — decision scan {row['h']}w; "
            f"{verdict}. " + "; ".join(details) + ".")


def _overall_fade_verdict(fams: dict, baseline: dict,
                          horizons=HORIZONS) -> str:
    """Direction-specific fade-family verdict using strict inference."""
    rows = _fade_row_scan(fams, baseline, horizons)
    costs = _fade_cost_table()

    short_families = {"rs_ratio upper stretch levels",
                      "lead_w 7+ rolling-over composites"}
    long_families = {"rs_ratio lower mirror levels", "lag_w mirror buckets"}
    short_rows = [r for r in rows if r["family"] in short_families or
                  "stretch rollover" in r["signal"]]
    long_rows = [r for r in rows if r["family"] in long_families or
                 "oversold turn-up" in r["signal"]]

    def confirmed(rs, sign):
        if sign < 0:
            return [r for r in rs if r["cluster"].get("mean", 0) < 0 and
                    r["effective_nw"] <= -FADE_EDGE_T_BAR]
        return [r for r in rs if r["cluster"].get("mean", 0) > 0 and
                r["effective_nw"] >= FADE_EDGE_T_BAR]

    def conventional(rs, sign):
        if sign < 0:
            return [r for r in rs if r["cluster"].get("mean", 0) < 0 and
                    r["effective_nw"] <= -CONVENTIONAL_T_BAR]
        return [r for r in rs if r["cluster"].get("mean", 0) > 0 and
                r["effective_nw"] >= CONVENTIONAL_T_BAR]

    def best_magnitude(rs, sign):
        cand = [r for r in rs
                if r["cluster"].get("mean", 0) * sign > 0]
        if not cand:
            return None
        return max(cand, key=lambda r: abs(r["cluster"]["mean"]))

    def economic(rs):
        econ = []
        for r in rs:
            mean = r["cluster"].get("mean", np.nan)
            if not np.isnan(mean) and mean < 0 and \
                    -mean >= costs[r["h"]]["total"]:
                econ.append(r)
        return econ

    def direction_text(label, rs, sign):
        conf = confirmed(rs, sign)
        conv = conventional(rs, sign)
        best = best_magnitude(rs, sign)
        econ = economic(rs) if sign < 0 else []
        best_txt = ("no finite same-direction scan" if best is None
                    else _fade_row_text(best))
        conf_econ = conf
        if sign < 0:
            conf_econ = [r for r in conf
                         if -r["cluster"].get("mean", 0.0) >=
                         costs[r["h"]]["total"]]
        if conf_econ:
            verdict = "EDGE"
            reason = ("at least one baseline-adjusted row clears the strict "
                      "NW+multiple-testing bar and the sign-specific economics "
                      "are nonzero after the cost screen")
        elif conf:
            verdict = "INCONCLUSIVE"
            reason = ("a row clears statistics but not the explicit short-cost "
                      "break-even screen")
        elif conv:
            verdict = "INCONCLUSIVE"
            reason = ("there is a same-direction conventionally significant "
                      "candidate, but none clears the strict statistical bar")
        else:
            verdict = "DEAD"
            reason = ("no same-direction row reaches even conventional "
                      "statistical significance; a cost-clearing point "
                      "estimate alone is not evidence of a harvestable effect")
        extra = ""
        if sign < 0:
            extra = (f"; cost-clearing negative rows ignoring significance: "
                     f"{len(econ)}")
        return (f"**{label}: {verdict}** — {reason}. Best same-direction "
                f"magnitude: {best_txt}{extra}.")

    return (direction_text("Fade/short overextension direction", short_rows, -1)
            + "\n\n"
            + direction_text("Mirror/long mean-reversion direction", long_rows, +1))


def _fade_contrast_table(contrasts: dict, horizons=HORIZONS) -> list:
    """Markdown table for fade attribution contrasts without T2 labels."""
    lines = [
        "| contrast | h | shared wks | cal cov | mean weekly contrast "
        "| contiguous NW t | gap-aware pair NW t | gap-aware cons NW t |",
        "|---|---|---|---|---|---|---|---|",
    ]
    # .items() is an exempt mapping iteration over six fixed attribution
    # contrast labels x three fixed horizons.
    for label, hs in contrasts.items():
        for h in horizons:  # constant tuple — fixed report horizons.
            c = hs[h]
            lines.append(
                f"| {label} | {h}w | "
                f"{c.get('shared_weeks', 0)}/{c.get('calendar_weeks', 0)} "
                f"| {_pct_plain(c.get('coverage'), 1)} "
                f"| {_pct(c.get('mean'))} | {_num(c.get('nw_t'))} "
                f"| {_num(c.get('pair_nw_t'))} "
                f"| {_num(c.get('conservative_nw_t'))} |")
    return lines


def _fade_short_economics_section(fams: dict, baseline: dict,
                                  horizons=HORIZONS) -> list:
    """Explicit short break-even table and magnitude screen."""
    costs = _fade_cost_table()
    rows = _fade_row_scan(fams, baseline, horizons)
    short_families = {"rs_ratio upper stretch levels",
                      "lead_w 7+ rolling-over composites"}
    short_rows = [r for r in rows if r["family"] in short_families or
                  "stretch rollover" in r["signal"]]
    negative = []
    for r in short_rows:
        mean = r["cluster"].get("mean", np.nan)
        if not np.isnan(mean) and mean < 0:
            capture = -mean
            negative.append((capture, r, capture >= costs[r["h"]]["total"]))
    negative.sort(key=lambda x: x[0], reverse=True)
    clearing = [x for x in negative if x[2]]

    lines = [
        "## SHORT-ECONOMICS — minimum excess decline needed to break even",
        "",
        "The engine's cost model is IBKR Pro Fixed **$0.005/share, minimum "
        "$1/order, cap 1% of trade value**, plus **5 bps slippage per side** "
        "and **50 bps/year short borrow**. For a representative $100/share "
        "ETF and an order large enough that the $1 minimum does not bind "
        "(roughly ≥$20k), commission is 0.5 bps/side; therefore one round "
        "trip costs 11 bps before borrow. If a small ticket makes the $1 "
        "minimum bind, the break-even is slightly higher. These costs are "
        "frictions on the short leg; they do not include market impact beyond "
        "the parameterized slippage. If the baseline-adjusted return were "
        "harvested as a short-signal/long-baseline-basket pair, the long "
        "basket leg would add its own round-trip costs, so these break-evens "
        "are a best-case standalone-short screen.",
        "",
        "| horizon | round-trip commission+slippage | borrow | break-even "
        "short capture |",
        "|---|---|---|---|",
    ]
    for h in horizons:  # constant tuple — fixed report horizons.
        c = costs[h]
        lines.append(f"| {h}w | {_pct(c['txn'])} | {_pct(c['borrow'])} "
                     f"| {_pct(c['total'])} |")
    lines += [
        "",
        "Interpretation: `wkΔ` is the mean baseline-adjusted forward excess "
        "return differential. For a short, the sign-flipped decision statistic "
        "is `-wkΔ`; a row is economically interesting only when `-wkΔ` is at "
        "least the horizon break-even above. Raw excess-vs-SPY is **not** the "
        "decision number because the equal-weight universe itself usually "
        "drags versus SPY.",
        "",
        "The screen below is restricted to the pre-registered short/"
        "overextension constructs (upper stretch, lead_w rolling-over, and "
        "rs_ratio≥105×SW). Negative lower-discount/lag/oversold-turn-up rows "
        "are failures of the mirror long hypothesis, not evidence for the "
        "user's overextension-fade hypothesis.",
        "",
    ]
    if clearing:
        lines.append("Pre-registered short rows whose magnitude clears "
                     "break-even **ignoring statistical significance**:")
        # justified: at most five rows printed; report formatting only.
        for capture, r, _ in clearing[:5]:
            lines.append(
                f"- {_fade_row_text(r)}: short capture {capture:.2%} "
                f"vs break-even {_pct(costs[r['h']]['total'])}.")
    else:
        best_txt = "no finite negative row"
        if negative:
            capture, r, _ = negative[0]
            best_txt = (f"largest is {_fade_row_text(r)} with capture "
                        f"{capture:.2%} vs break-even "
                        f"{_pct(costs[r['h']]['total'])}")
        lines.append("**No pre-registered short/overextension row clears "
                     "the short break-even magnitude even before statistical "
                     "significance** — " + best_txt + ".")
    lines.append("")
    return lines


def _fade_key_findings(fams: dict, direct_contrasts: dict) -> list:
    """Compact dynamic answers to the three pre-registered questions."""
    upper = fams["rs_ratio upper stretch levels"]
    lower = fams["rs_ratio lower mirror levels"]
    rolling = fams["lead_w 7+ rolling-over composites"]
    lagb = fams["lag_w mirror buckets"]
    stretch = fams["stretch × rollover composites"]

    upper_names = [
        ("100–102", "rs_ratio 100–102 (mild stretch)"),
        ("102–105", "rs_ratio 102–105 (moderate stretch)"),
        ("105–110", "rs_ratio 105–110 (large stretch)"),
        ("≥110", "rs_ratio ≥110 (extreme stretch)"),
    ]
    lower_names = [
        ("98–100", "rs_ratio 98–100 (mild discount)"),
        ("95–98", "rs_ratio 95–98 (moderate discount)"),
        ("90–95", "rs_ratio 90–95 (large discount)"),
        ("≤90", "rs_ratio ≤90 (extreme discount)"),
    ]

    def cm(fam, sig, h):
        return _cluster(fam[sig][h]).get("mean", np.nan)

    def nw(fam, sig, h):
        return _effective_composite_nw(_cluster(fam[sig][h]))

    upper13 = [(lab, cm(upper, sig, 13)) for lab, sig in upper_names]
    lower13 = [(lab, cm(lower, sig, 13)) for lab, sig in lower_names]
    upper_txt = ", ".join(f"{lab} {_pct(v)}" for lab, v in upper13)
    lower_txt = ", ".join(f"{lab} {_pct(v)}" for lab, v in lower13)
    upper_neg13 = sum(1 for _, v in upper13 if v < 0)
    xext1, xext4 = cm(upper, upper_names[-1][1], 1), \
        cm(upper, upper_names[-1][1], 4)
    xnw1, xnw4 = nw(upper, upper_names[-1][1], 1), \
        nw(upper, upper_names[-1][1], 4)

    exact = "lead_w 7+ × heading SE/SW (exact rollover hypothesis)"
    exact_txt = "; ".join(
        f"{h}w {_pct(cm(rolling, exact, h))}/NW "
        f"{_num(nw(rolling, exact, h))}" for h in HORIZONS)
    roll_c = direct_contrasts[
        "lead7 SE/SW rollover minus lead7 NE persistence"]
    roll_txt = "; ".join(f"{h}w {_pct(roll_c[h].get('mean'))}/NW "
                         f"{_num(roll_c[h].get('nw_t'))}" for h in HORIZONS)

    sw_name = "rs_ratio ≥105 × heading SW (stretch rollover)"
    sw_txt = "; ".join(
        f"{h}w {_pct(cm(stretch, sw_name, h))}/NW "
        f"{_num(nw(stretch, sw_name, h))}" for h in HORIZONS)
    sw_c = direct_contrasts["stretch SW minus stretch not-SW"]
    swc13 = sw_c[13]
    swc_eff = _effective_composite_nw(swc13)
    swc_bar_read = "clears" if abs(swc_eff) >= FADE_EDGE_T_BAR \
        else "remains below"

    low_c = direct_contrasts[
        "extreme lower discount minus mild lower discount"]
    low_txt = "; ".join(f"{h}w {_pct(low_c[h].get('mean'))}/NW "
                        f"{_num(low_c[h].get('nw_t'))}" for h in HORIZONS)
    lag7 = "LAGGING, lag_w 7+"
    os_name = "rs_ratio ≤95 × heading NE (oversold turn-up)"

    if upper_neg13 == 0:
        stretch_answer = ("No: every upper-stretch bucket has positive "
                          "baseline-adjusted 13w wkΔ")
    else:
        stretch_answer = (f"Only {upper_neg13}/4 upper-stretch buckets are "
                          "negative at 13w")
    return [
        "## Key findings by pre-registered question",
        "",
        f"1. **Is there a stretch level where forward excess turns negative?** "
        f"{stretch_answer} — {upper_txt}. The extreme ≥110 bucket is "
        f"small-negative only at 1w/4w ({_pct(xext1)}/NW {_num(xnw1)} and "
        f"{_pct(xext4)}/NW {_num(xnw4)}), then positive at 13w. This is "
        "not the overextension/fade pattern; long-horizon momentum persists, "
        "although the ordering across adjacent buckets is not strictly monotone.",
        "",
        f"2. **Does extended rollover fade?** The exact lead_w7+×SE/SW mask "
        f"is baseline-adjusted positive, not negative: {exact_txt}. The "
        "paired rollover-minus-persistent-NE contrast is negative "
        f"({roll_txt}), so rollover is worse than continued NE leadership, "
        "but it is still not a negative baseline-adjusted short signal.",
        "",
        f"3. **Does stretch×SW sharpen the fade?** No — rs_ratio≥105×SW is "
        f"positive versus baseline: {sw_txt}. Worse for the fade hypothesis, "
        "the direct SW-minus-not-SW contrast at the same stretch is positive "
        f"at 13w ({_pct(swc13.get('mean'))}, contiguous NW "
        f"{_num(swc13.get('nw_t'))}, gap-aware "
        f"{_num(swc13.get('pair_nw_t'))}/{_num(swc13.get('conservative_nw_t'))}); "
        f"this anti-fade attribution contrast {swc_bar_read} the strict "
        f"|NW t|≥{FADE_EDGE_T_BAR:.1f} bar. SW conditioning selects "
        "better—not worse—forward performance in this sample.",
        "",
        f"4. **Does the lower mirror mean-revert upward?** No robustly. "
        f"13w lower-bucket wkΔ: {lower_txt}. Extreme-minus-mild lower "
        f"discount is negative at every horizon ({low_txt}), indicating "
        "downward persistence rather than oversold mean-reversion. "
        f"lag_w7+ 13w is {_pct(cm(lagb, lag7, 13))}/NW "
        f"{_num(nw(lagb, lag7, 13))}, and oversold×NE 13w is "
        f"{_pct(cm(stretch, os_name, 13))}/NW "
        f"{_num(nw(stretch, os_name, 13))}.",
        "",
    ]


def render_fade_report(frames: dict, study: dict, universe: Sequence[str],
                       horizons=HORIZONS) -> str:
    """Render the RRG-EDGE-T3 overextension/fade efficacy report."""
    baseline, fams = study["baseline"], study["families"]
    direct_contrasts = study.get("direct_contrasts", {})
    d = frames["dates"]
    n_pool = int(baseline_mask(frames).to_numpy().sum())
    rows = _fade_row_scan(fams, baseline, horizons)
    min_row_n = min((r["s"]["n"] for r in rows), default=0)
    low_power_rows = sum(1 for r in rows if r["s"]["n"] < LOW_POWER_N)
    effective_rows = [r for r in rows if not np.isnan(r["effective_nw"])]
    clearing_rows = [r for r in effective_rows
                     if abs(r["effective_nw"]) >= FADE_EDGE_T_BAR]
    max_eff = max((abs(r["effective_nw"]) for r in effective_rows),
                  default=np.nan)
    if clearing_rows:
        multiple_testing_read = (
            f"**Multiple-testing outcome:** {len(clearing_rows)} "
            "pre-registered fade rows clear the strict bar after sparse-row "
            "exact-calendar inference.")
    else:
        multiple_testing_read = (
            "**Multiple-testing outcome:** after exact-calendar gap-aware "
            "inference on sparse rows (<30% calendar coverage), **no "
            "pre-registered fade row clears the strict "
            f"|NW t|≥{FADE_EDGE_T_BAR:.1f} bar in either direction** "
            f"(maximum |effective NW t|={_num(max_eff)}).")

    upper = fams["rs_ratio upper stretch levels"]
    lower = fams["rs_ratio lower mirror levels"]
    rolling = fams["lead_w 7+ rolling-over composites"]
    lagb = fams["lag_w mirror buckets"]
    stretch = fams["stretch × rollover composites"]
    summary_specs = [
        ("extreme upper stretch rs_ratio ≥110",
         upper["rs_ratio ≥110 (extreme stretch)"]),
        ("exact rollover lead_w 7+ × heading SE/SW",
         rolling["lead_w 7+ × heading SE/SW (exact rollover hypothesis)"]),
        ("stretch rollover rs_ratio ≥105 × heading SW",
         stretch["rs_ratio ≥105 × heading SW (stretch rollover)"]),
        ("extreme lower discount rs_ratio ≤90",
         lower["rs_ratio ≤90 (extreme discount)"]),
        ("extended LAGGING lag_w 7+",
         lagb["LAGGING, lag_w 7+"]),
        ("oversold turn-up rs_ratio ≤95 × heading NE",
         stretch["rs_ratio ≤95 × heading NE (oversold turn-up)"]),
    ]
    summary_lines = ["## Summary answer — headline rows in PnL-vs-SPY format",
                     ""]
    # justified: six fixed pre-registered headline rows; report formatting.
    for label, hs in summary_specs:
        summary_lines.append(_pnl_answer_line(
            label, hs[13], baseline[13], 13, FADE_EDGE_T_BAR,
            composite=True))
    summary_lines += [
        "",
        "## Overall verdict on the fade hypothesis family",
        "",
        _overall_fade_verdict(fams, baseline, horizons),
        "",
        "Verdict rule: **EDGE** requires a same-direction baseline-adjusted "
        "row clearing the strict NW+multiple-testing bar and, for shorts, the "
        "cost screen; **INCONCLUSIVE** requires at least conventional "
        "|NW t|≥2 evidence in that direction; otherwise the direction is "
        "**DEAD**. Cost-clearing noise by itself is not evidence.",
        "",
    ] + _fade_key_findings(fams, direct_contrasts) + [
        multiple_testing_read,
        "",
    ]

    L = [
        "# RRA Signal Efficacy — overextension/fade study",
        "",
        f"Generated by `scripts/rra_signal_study.py --fade` "
        f"(RRG-EDGE-T3). Universe: {len(universe)} ETFs. Metric index: "
        f"{d.min().date()} → {d.max().date()} ({len(d)} weekly dates). "
        f"Pool: {n_pool:,} valid ticker-weeks. Horizons: 1/4/13 weeks.",
        "",
    ] + summary_lines + [
        "## Decision statistic — short signs and universe drag",
        "",
        "For a **short** candidate the decision statistic is the sign-flipped "
        "baseline-adjusted differential: `-wkΔ` and `-NW t`. A fade signal is "
        "real only when the original baseline-adjusted differential is "
        "significantly **negative** after the strict bar and the sign-flipped "
        "magnitude is large enough to pay short costs. Raw excess-vs-SPY "
        "numbers are contaminated by universe drag: the equal-weight universe "
        "often trails SPY, so a negative raw-vs-SPY mean can occur even when "
        "the signal is no worse than a random universe ETF. All directional "
        "verdicts below therefore use the weekly cross-sectional "
        "signal-minus-baseline differential, not raw-vs-SPY.",
        "",
        "## Pre-registered family and exact definitions",
        "",
        "The family is deliberately small: **18 constructs × 3 horizons = 54 "
        "inferable cells**. The multiple-testing bar is **|NW t|≥"
        f"{FADE_EDGE_T_BAR:.1f}**, a conservative rounded version of the "
        "two-sided Bonferroni normal critical value (~3.36) for 54 correlated "
        "cells. Rows with n<100 events are LOW-POWER.",
        "",
        "1. **rs_ratio LEVEL buckets** (states, not cross events): upper "
        "100–102 / 102–105 / 105–110 / ≥110 and lower mirror 98–100 / "
        "95–98 / 90–95 / ≤90. This tests whether forward excess eventually "
        "turns negative with stretch or remains monotone momentum.",
        "2. **Rolling-over composites:** trailing `lead_w` 7+ split by "
        "heading NE / SE / SW / NW, plus the user's exact combined SE/SW "
        "rollover mask. `lead_w` is the trailing 12-week LEADING count; the "
        "mask is not gated on still being in LEADING, because a rollover can "
        "already be in WEAKENING.",
        "3. **lag_w mirror buckets:** currently LAGGING with lag_w 1–2 / "
        "3–6 / 7+, testing whether extended LAGGING mean-reverts upward or "
        "persists downward.",
        "4. **Stretch × rollover composites:** rs_ratio ≥105 × heading SW "
        "and the mirror rs_ratio ≤95 × heading NE.",
        "",
        "Bucket-boundary convention: upper/interior bins are left-closed/"
        "right-open; the lower 90–95 bin excludes exactly 90 so the stated "
        "≤90 tail does not overlap it. Exact equality is measure-zero in "
        "the floating metric data.",
        "",
        "**Inference:** same machinery as T1/T2 — weekly cross-sectional "
        "mean signal-minus-baseline differentials, contiguous Newey-West lag "
        "equal to horizon, and exact-calendar gap-aware NW pair-normalized / "
        "conservative variants. Inferential wording uses the pair-normalized "
        f"gap-aware statistic when coverage is <{SPARSE_COVERAGE_THRESHOLD:.0%} "
        "of the metric calendar; denser rows use contiguous NW. Both variants "
        "are tabled for every row. Rows with at least one observation in "
        f"this run: {len(rows)}; rows with finite effective NW inference: "
        f"{len(effective_rows)}; minimum row n={min_row_n:,}; "
        f"LOW-POWER n<100 rows={low_power_rows}.",
        "",
        "## Baseline (all valid ticker-weeks)",
        "",
        "| h | n | mean ret | med ret | mean exc | med exc | exc std "
        "| hit% | t |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for h in horizons:  # constant tuple — fixed report horizons.
        s = baseline[h]
        L.append(
            f"| {h}w | {s['n']} | {_pct(s['ret_mean'])} "
            f"| {_pct(s['ret_med'])} | {_pct(s['exc_mean'])} "
            f"| {_pct(s['exc_med'])} | {_pct_plain(s['exc_std'])} "
            f"| {_pct_plain(s['hit'], 1)} | {_num(s['t'])} |")

    for fam_name in ("rs_ratio upper stretch levels",
                     "rs_ratio lower mirror levels",
                     "lead_w 7+ rolling-over composites",
                     "lag_w mirror buckets",
                     "stretch × rollover composites"):
        L += ["", f"## Results — {fam_name}", ""]
        L += _composite_stats_table(fams[fam_name], baseline, horizons,
                                    weekly_dir=True)

    L += [
        "",
        "## Direct paired attribution contrasts",
        "",
        "These rows pair only weeks where BOTH masks have observations and "
        "subtract their weekly baseline-adjusted differentials. Positive "
        "extreme-minus-mild upper-stretch values support monotone momentum; "
        "negative values support overextension. For lower discounts, positive "
        "extreme-minus-mild values support oversold mean-reversion upward. "
        "Rollover-minus-NE negative values support the user's rollover-fade "
        "hypothesis. These are attribution diagnostics, not extra independent "
        "hypotheses.",
        "",
    ]
    L += _fade_contrast_table(direct_contrasts, horizons)
    L += [""]
    L += _fade_short_economics_section(fams, baseline, horizons)

    L += ["", "## Verdicts per row", ""]
    for fam in fams.values():
        for sig, hs in fam.items():
            L.append(_fade_verdict_line(sig, hs, baseline,
                                        FADE_EDGE_T_BAR))

    L += [
        "",
        "## Interpretation notes and caveats",
        "",
        "- **State density differs by bucket:** extreme tails and especially "
        "rs_ratio ≥105 × heading SW can have very few independent event-weeks. "
        "n<100 rows are LOW-POWER; sparse rows also use exact-calendar "
        "inference in wording.",
        "- **Level is not timing:** rs_ratio level buckets are states and can "
        "persist for many overlapping weeks. Newey-West corrects mechanical "
        "overlap imperfectly; clustered macro episodes remain partially "
        "dependent.",
        "- **Universe drag is not edge:** raw excess-vs-SPY columns are shown "
        "for transparency and user-format PnL lines, but the decision number "
        "is the baseline-adjusted differential.",
        "- **Short economics are one-sided frictions:** the break-even screen "
        "uses 50 bps/year borrow plus the engine's round-trip cost model. It "
        "does not include borrow spikes, recall risk, dividend friction, or "
        "market impact beyond 5 bps/side.",
        "- **No production endorsement:** even a statistically cleared row "
        "would remain in-sample evidence until replicated out of sample.",
        "",
    ]
    return "\n".join(L)


def render_report(frames: dict, study: dict, universe: Sequence[str],
                  horizons=HORIZONS) -> str:
    """The full markdown report (methodology → baseline → per-family
    tables → verdicts → caveats)."""
    baseline, fams = study["baseline"], study["families"]
    d = frames["dates"]
    n_pool = int(baseline_mask(frames).to_numpy().sum())
    scan_rows = _scan_all_rows(fams, baseline, horizons)
    res = fams["residence"]
    trans = fams["transitions"]

    w13 = res["WEAKENING"][13]
    w13cl = _cluster(w13)
    if w13cl.get("mean", 0) > 0 and \
            w13cl.get("nw_t", 0) >= EDGE_T_BAR:
        weakening_verdict = (
            "WEAKENING residence at 13w is a confirmed LONG edge under "
            "the NW + multiple-testing bar.")
    elif w13cl.get("mean", 0) > 0 and \
            w13cl.get("nw_t", 0) >= CONVENTIONAL_T_BAR:
        weakening_verdict = (
            "WEAKENING residence at 13w is **inconclusive-but-positive**: "
            "the sign is positive and the NW statistic is conventionally "
            "significant, but it does not clear the multiple-testing bar, "
            "so it is not confirmed edge. Confirmation would require more "
            "independent WEAKENING episodes (not just overlapping weekly "
            "marks) and out-of-sample forward observation preserving the "
            "sign and magnitude.")
    else:
        weakening_verdict = (
            "WEAKENING residence at 13w does not currently establish a "
            "long edge after cluster-robust inference.")

    summary_lines = [
        "## Summary answer — headline signals in PnL-vs-SPY format",
        "",
        _pnl_answer_line("LEADING residence", res["LEADING"][1],
                         baseline[1], 1),
        _pnl_answer_line("golden cross IMPROVING→LEADING",
                         trans["IMPROVING→LEADING"][4], baseline[4], 4),
        _pnl_answer_line("WEAKENING residence", w13, baseline[13], 13),
        _pnl_answer_line("IMPROVING residence", res["IMPROVING"][4],
                         baseline[4], 4),
        "",
        "**Bottom line:** " + weakening_verdict,
        "",
    ]

    L = [
        "# RRA Signal-Efficacy Study — does any RRG metric predict forward returns?",
        "",
        f"Generated by `scripts/rra_signal_study.py` (RRG-EDGE-T1). "
        f"Universe: {len(universe)} ETFs (99-ticker preset incl. SGOV). "
        f"Metric index: {d.min().date()} → {d.max().date()} "
        f"({len(d)} weekly dates, relaxed ≥50%-valid mask — same "
        f"definitions as dashboard/engine, verbatim `compute_rrg`, "
        f"period=14 vs SPY). Pool: {n_pool:,} valid ticker-weeks.",
        "",
    ] + summary_lines + [
        "## Methodology",
        "",
        "- For each ticker-week with valid metrics, forward returns "
        "`ret_h = Close[t+h]/Close[t] − 1` on the weekly pivot grid; "
        "`excess_h = ret_h − SPY_ret_h`. Events within h weeks of "
        "2026-12-04 are skipped (NaN horizon masking).",
        "- Per signal × horizon: n events, mean/median absolute fwd "
        "return, mean/median excess fwd return, hit rate P(excess>0), "
        "excess std, and a raw per-event t = mean/SE. That raw t is "
        "descriptive only because events overlap and cluster.",
        "- `Δexc`/`evt Δt` compare event-average excess returns with "
        "the unconditional baseline using the original naive Welch-style "
        "per-event statistic. They are retained for continuity but are "
        "not the decision statistic.",
        "- Cluster-robust inference: for each signal and horizon, each "
        "week first contributes one cross-sectional mean differential "
        "`mean(excess | signal week) − mean(excess | all valid tickers)`; "
        "`wkΔ` is the mean of that weekly series, `wk naive t` treats "
        "those weekly observations as independent, and `NW t` applies a "
        "Bartlett Newey-West correction with lag equal to the horizon "
        "(1/4/13). Verdicts use `NW t`.",
        "- `dir` is now descriptive and baseline-adjusted: LONG-lean / "
        "SHORT-lean / flat follows the sign of `Δexc`. It does not use "
        "raw-vs-SPY t, because the whole equal-weight pool trails "
        "cap-weighted SPY (universe drag).",
        "- The word `edge` is reserved for a differential significant "
        "under BOTH Newey-West and the multiple-testing bar "
        f"|NW t|≥{EDGE_T_BAR:.1f}. Positive or negative readings at "
        "ordinary |t|≈2–3 are candidates/inconclusive, not edge.",
        "- Baseline = the same stats over ALL valid ticker-weeks — "
        "'holding a random universe ETF'. This is the honest 'does the "
        "signal beat a random universe pick' comparison; raw excess "
        "versus SPY is still reported because the user asked for PnL "
        "versus holding SPY.",
        "",
        "## Baseline (all ticker-weeks)",
        "",
        "| h | n | mean ret | med ret | mean exc | med exc | exc std "
        "| hit% | t |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for h in horizons:  # constant tuple — fixed report horizons.
        s = baseline[h]
        L.append(
            f"| {h}w | {s['n']} | {_pct(s['ret_mean'])} "
            f"| {_pct(s['ret_med'])} | {_pct(s['exc_mean'])} "
            f"| {_pct(s['exc_med'])} | {_pct_plain(s['exc_std'])} "
            f"| {_pct_plain(s['hit'], 1)} | {_num(s['t'])} |")

    L += [
        "",
        "## 1. Directed quadrant transitions (prev → cur)",
        "",
        "All 16 pairs with n≥20. The RRA-cycle four are bolded in the "
        "verdict. Continuations (X→X) included for completeness.",
        "",
    ]
    L += _stats_table(fams["transitions"], baseline, horizons,
                      min_n=MIN_N_REPORT)
    L += [
        "",
        "## 2. rs_ratio 100-crosses",
        "",
    ]
    L += _stats_table(fams["ratio_cross"], baseline, horizons)
    L += [
        "",
        "## 3. rs_momentum 100-crosses (+ engine alt entry)",
        "",
    ]
    L += _stats_table(fams["momentum_cross"], baseline, horizons)
    L += [
        "",
        "## 4. Heading flips",
        "",
    ]
    L += _stats_table(fams["heading_flip"], baseline, horizons)
    L += [
        "",
        "## 5. Quadrant residence (state, not event)",
        "",
        "Forward return conditioned on the CURRENT quadrant — the "
        "most basic test of the RRA thesis.",
        "",
    ]
    L += _stats_table(fams["residence"], baseline, horizons)
    L += [
        "",
        "## 6. Velocity direction (state)",
        "",
    ]
    L += _stats_table(fams["vel_dir"], baseline, horizons)
    L += [
        "",
        "## 7. LEADING persistence buckets (lead_w = weeks of the "
        "trailing 12 spent LEADING)",
        "",
    ]
    L += _stats_table(fams["lead_buckets"], baseline, horizons)

    # ---------------- verdicts ----------------
    L += [
        "",
        "## VERDICT — per signal family",
        "",
        "- " + _weakening_family_verdict(trans, res,
                                         fams["lead_buckets"], baseline),
        "- " + _verdict_transitions(trans, baseline),
        "- " + _verdict_simple(
            "rs_ratio crosses", fams["ratio_cross"], baseline,
            ["rs_ratio ↑100 (prev<100 → ≥100)",
             "rs_ratio ↓100 (prev≥100 → <100)"]),
        "- " + _verdict_simple(
            "rs_momentum crosses", fams["momentum_cross"], baseline,
            ["rs_momentum ↑100 (prev<100 → ≥100)",
             "rs_momentum ↓100 (prev≥100 → <100)",
             "momentum ↑100 while ratio≥100 (alt entry)"]),
        "- " + _verdict_simple(
            "Heading flips", fams["heading_flip"], baseline,
            ["heading → NE (↗)", "heading → SW (↙)"]),
        "- " + _verdict_simple(
            "Quadrant residence", res, baseline,
            ["LEADING", "LAGGING", "IMPROVING", "WEAKENING"]),
        "- " + _verdict_simple(
            "Velocity direction", fams["vel_dir"], baseline,
            ["ACCELERATING", "DECELERATING"]),
        "- " + _verdict_simple(
            "LEADING persistence", fams["lead_buckets"], baseline,
            ["LEADING, lead_w 1–2", "LEADING, lead_w 3–6",
             "LEADING, lead_w 7+"]),
        "",
    ]

    # Overall answer: scan every signal at every horizon using the
    # cluster-robust statistic; no h=4-only shortcut.
    L += _overall_scan_text(scan_rows)

    L += [
        "## Honest caveats",
        "",
        "- **Event clustering / overlap:** the same ticker generates "
        "consecutive events (a 6-week LEADING stay = 6 residence "
        "'events'), and one market week contributes up to 99 correlated "
        "ticker-events. The tables therefore show naive event statistics "
        "only as descriptive evidence; inference uses one cross-sectional "
        "mean differential per week plus Newey-West. Even after that "
        "correction, overlapping h-week returns remain autocorrelated — "
        "the NW lag is a correction, not magic independent data.",
        "- **Multiple testing:** ~35 signals × 3 horizons ≈ 100 scan "
        "rows. A few conventional |t|≥2 readings are expected by chance "
        f"alone; this report reserves the word 'edge' for |NW t|≥"
        f"{EDGE_T_BAR:.1f}, approximately the Bonferroni bar.",
        "- **Baseline overlap:** the random-universe baseline includes "
        "the signal's own events. That makes the contrast slightly "
        "conservative for large states (e.g. LEADING residence) relative "
        "to a signal-vs-complement test; it is retained because the "
        "user-facing question is 'beat a random universe pick'.",
        "- **Composition drift / survivorship flavour:** newer ETFs "
        "(SGOV 2020, many thematic funds mid-2010s) enter the pool "
        "mid-window; the 2012-2015 slice is a different universe mix "
        "than 2024-2026.",
        "- **No transaction costs at signal level:** a +0.1%/wk mean "
        "excess can be eaten by the turnover the signal implies.",
        "- **Same-bar convention:** signal at Friday close, return "
        "from that close — mildly optimistic vs Monday execution.",
        "",
    ]
    return "\n".join(L)


# ------------------------------------------------------------------
# CLI — the only part that touches Flight
# ------------------------------------------------------------------


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(
        description="RRA-EDGE signal-efficacy event study.")
    parser.add_argument("--out", default=None,
                        help="report path (default depends on study mode)")
    parser.add_argument("--composites", action="store_true",
                        help="run the RRG-EDGE-T2 composite-signal study "
                             "and write rra_signal_efficacy_composites.md")
    parser.add_argument("--fade", action="store_true",
                        help="run the RRG-EDGE-T3 overextension/fade study "
                             "and write rra_signal_efficacy_fade.md")
    parser.add_argument("--no-write", action="store_true",
                        help="compute + print summary; write nothing")
    args = parser.parse_args(argv)

    import rrg_portfolio as rp
    from rrg_dashboard import RRG_PRESETS

    _, pivot, _ = rp._load_prices(EVAL_START)
    universe = rp.build_universe()
    min_valid = int(np.ceil(MIN_VALID_FRAC * len(universe)))
    frames = rp.compute_metric_frames(
        pivot, universe, BENCHMARK, RRG_PRESETS["ETFs"]["period"],
        min_valid=min_valid)
    fwd = forward_return_frames(pivot, BENCHMARK)
    print(f"pool: {int(baseline_mask(frames).to_numpy().sum()):,} "
          f"ticker-weeks on {len(frames['dates'])} dates")

    if args.fade:
        study = run_fade_study(frames, fwd)
        report = render_fade_report(frames, study, universe)
        out = args.out or str(FADE_OUT_PATH)
        rolling = study["families"]["lead_w 7+ rolling-over composites"]
        name = "lead_w 7+ × heading SE/SW (exact rollover hypothesis)"
        s = rolling[name][13]
        cl = _cluster(s)
        print(f"headline fade lead7×SE/SW 13w: "
              f"ret {_pct(s['ret_mean'])}, exc {_pct(s['exc_mean'])}, "
              f"wkΔ {_pct(cl['mean'])}, contiguous NW t={_num(cl['nw_t'])}, "
              f"gap NW {_num(cl.get('pair_nw_t'))}/"
              f"{_num(cl.get('conservative_nw_t'))}, n={s['n']}")
    elif args.composites:
        study = run_composite_study(frames, fwd)
        report = render_composites_report(frames, study, universe)
        out = args.out or str(COMPOSITE_OUT_PATH)
        headline = study["families"][
            "LAGGING→IMPROVING headline composites"]
        name = "LAGGING→IMPROVING × NE × velocity top-25% pooled"
        s = headline[name][4]
        cl = _cluster(s)
        b4 = study["baseline"][4]
        print(f"headline composite L→I×NE×top-25% velocity 4w: "
              f"ret {_pct(s['ret_mean'])}, exc {_pct(s['exc_mean'])}, "
              f"wkΔ {_pct(cl['mean'])}, NW t={_num(cl['nw_t'])}, "
              f"n={s['n']}; baseline 4w exc {_pct(b4['exc_mean'])}")
    else:
        study = run_study(frames, fwd)
        report = render_report(frames, study, universe)
        out = args.out or str(OUT_PATH)
        b1, b4 = study["baseline"][1], study["baseline"][4]
        lead = study["families"]["residence"]["LEADING"][1]
        ld, ldt = _diff(lead, b1)
        print(f"baseline 4w: mean exc {_pct(b4['exc_mean'])}, n={b4['n']}")
        print(f"LEADING residence 1w: mean exc {_pct(lead['exc_mean'])} vs "
              f"base {_pct(b1['exc_mean'])} (Δ={_pct(ld)}, "
              f"Δt={_num(ldt)}), n={lead['n']}")

    if not args.no_write:
        Path(out).write_text(report, encoding="utf-8")
        print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
