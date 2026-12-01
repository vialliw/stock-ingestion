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


def cluster_stats(mask: pd.DataFrame, base_mask: pd.DataFrame,
                  exc: pd.DataFrame, horizon: int) -> dict:
    """Convenience wrapper used by the study: weekly differential series
    plus Newey-West inference at lag ~= the horizon length."""
    series = weekly_differential_series(mask, base_mask, exc)
    out = newey_west_mean_t(series, lag=horizon)
    out["series"] = series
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


def _edge_word(s: dict, b: dict) -> str:
    """Verdict phrase using Newey-West inference and the multiple-
    testing bar.  The word ``edge`` is deliberately reserved for
    differentials whose NW statistic clears ``EDGE_T_BAR`` in the same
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
    if d > 0 and nw >= EDGE_T_BAR:
        return f"LONG edge vs baseline — significant after NW + multiple-testing bar ({stat})"
    if d < 0 and nw <= -EDGE_T_BAR:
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


def _pnl_answer_line(label: str, s: dict, b: dict, h: int) -> str:
    """Answer in the user's explicit PnL-vs-SPY format, then add the
    baseline-adjusted read.  SPY's same-event mean is backed out as
    mean absolute return minus mean excess return (identical event set)."""
    spy_same = s["ret_mean"] - s["exc_mean"]
    d_evt, _ = _diff(s, b)
    cl = _cluster(s)
    lag = cl.get("lag", h)
    return (
        f"- **{label}, {h}w:** PnL of {_pct(s['ret_mean'])} in "
        f"{_period_text(h)} vs {_pct(spy_same)} in same period holding "
        f"SPY (raw excess {_pct(s['exc_mean'])}). Baseline-adjusted: "
        f"random-universe baseline excess {_pct(b['exc_mean'])}, event "
        f"differential {_pct(d_evt)}, weekly-cluster differential "
        f"{_pct(cl['mean'])} (naive wk t={_num(cl['naive_t'])}, "
        f"NW({int(lag)}) t={_num(cl['nw_t'])}) → "
        f"{_edge_word(s, b)}.")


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
    parser.add_argument("--out", default=str(OUT_PATH),
                        help="report path (default docs/rra/"
                             "rra_signal_efficacy.md)")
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
    study = run_study(frames, fwd)
    report = render_report(frames, study, universe)

    b1, b4 = study["baseline"][1], study["baseline"][4]
    lead = study["families"]["residence"]["LEADING"][1]
    ld, ldt = _diff(lead, b1)
    print(f"pool: {int(baseline_mask(frames).to_numpy().sum()):,} "
          f"ticker-weeks on {len(frames['dates'])} dates")
    print(f"baseline 4w: mean exc {_pct(b4['exc_mean'])}, n={b4['n']}")
    print(f"LEADING residence 1w: mean exc {_pct(lead['exc_mean'])} vs "
          f"base {_pct(b1['exc_mean'])} (Δ={_pct(ld)}, "
          f"Δt={_num(ldt)}), n={lead['n']}")
    if not args.no_write:
        Path(args.out).write_text(report, encoding="utf-8")
        print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
