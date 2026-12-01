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
    # justified: ~35 signal masks x 3 horizons; each summarize is a
    # single vectorized masked reduction — the loop only enumerates
    # the small signal catalogue, not the data.
    for fam, sigs in masks.items():
        families[fam] = {
            sig: {h: summarize(m, ret, exc)
                  for h, (ret, exc) in fwd.items()}
            for sig, m in sigs.items()
        }
    return {"baseline": baseline, "families": families, "masks": masks}


# ------------------------------------------------------------------
# Report rendering
# ------------------------------------------------------------------


def _pct(x, digits=2) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) \
        else f"{x * 100:+.{digits}f}%"


def _num(x, digits=2) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) \
        else f"{x:.{digits}f}"


def _dir_label(s: dict) -> str:
    """Long/short interpretation of one signal-horizon stat row —
    on the RAW excess-vs-SPY (positive = long signal, negative =
    shortable vs SPY, ~0 = none)."""
    if s["n"] == 0 or np.isnan(s["t"]):
        return "—"
    if s["t"] >= 2 and s["exc_mean"] > 0:
        return "LONG"
    if s["t"] <= -2 and s["exc_mean"] < 0:
        return "SHORT"
    if s["exc_mean"] > 0:
        return "long?"
    if s["exc_mean"] < 0:
        return "short?"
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
    """Markdown rows: one per (signal, horizon).  Δexc/Δt compare the
    signal to the unconditional baseline at the same horizon."""
    lines = [
        "| signal | h | n | mean ret | med ret | mean exc | med exc "
        "| exc std | hit% | t | Δexc | Δt | dir |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for sig, hs in sig_stats.items():
        max_n = max((hs[h]["n"] for h in hs), default=0)
        if max_n < min_n:
            continue
        for h in horizons:  # constant tuple — fixed report horizons.
            s = hs[h]
            d, dt = _diff(s, baseline[h])
            lines.append(
                f"| {sig} | {h}w | {s['n']} | {_pct(s['ret_mean'])} "
                f"| {_pct(s['ret_med'])} | {_pct(s['exc_mean'])} "
                f"| {_pct(s['exc_med'])} | {_pct(s['exc_std'])} "
                f"| {_pct(s['hit'], 1)} | {_num(s['t'])} "
                f"| {_pct(d)} | {_num(dt)} | {_dir_label(s)} |")
    return lines


def _edge_word(s: dict, b: dict) -> str:
    """edge / no edge / inconclusive — judged on the signal-vs-
    baseline differential, with the raw-vs-SPY direction noted."""
    if s["n"] < MIN_N_REPORT or np.isnan(s["exc_mean"]):
        return "inconclusive (thin n)"
    d, dt = _diff(s, b)
    if np.isnan(dt):
        return "inconclusive"
    if dt >= 2:
        return f"LONG edge vs baseline (Δ={_pct(d)})"
    if dt <= -2:
        return f"SHORT edge vs baseline (Δ={_pct(d)})"
    return "no edge vs baseline"


def _verdict_transitions(stats: dict, baseline: dict) -> str:
    parts = []
    # justified: 4-name constant — the canonical RRA cycle.
    for name in CYCLE_FOUR:
        s4 = stats[name][4]
        s1 = stats[name][1]
        parts.append(
            f"{name}: 1w {_pct(s1['exc_mean'])} (t={_num(s1['t'])}), "
            f"4w {_pct(s4['exc_mean'])} (t={_num(s4['t'])}, "
            f"n={s4['n']}) → {_edge_word(s4, baseline[4])}")
    # Notable non-adjacent jumps: largest |Δt| at 4w outside the cycle.
    others = [(n, hs[4]) for n, hs in stats.items()
              if n not in CYCLE_FOUR
              and n.split("→")[0] != n.split("→")[1]]
    others.sort(key=lambda x: -abs(_diff(x[1], baseline[4])[1])
                if not np.isnan(_diff(x[1], baseline[4])[1]) else 0)
    note = "; ".join(
        f"{n} 4w {_pct(s['exc_mean'])} "
        f"(Δ={_pct(_diff(s, baseline[4])[0])}, n={s['n']})"
        for n, s in others[:3])
    return ("**Directed quadrant transitions** — " + "; ".join(parts)
            + f". Notable non-adjacent jumps: {note}.")


def _verdict_simple(title: str, stats: dict, baseline: dict,
                    focus: Sequence[str], h: int = 4) -> str:
    parts = []
    # justified: small fixed focus list (2-4 named signals).
    for name in focus:
        s = stats[name][h]
        parts.append(
            f"{name}: {h}w {_pct(s['exc_mean'])} vs base "
            f"{_pct(baseline[h]['exc_mean'])} "
            f"(Δt={_num(_diff(s, baseline[h])[1])}, n={s['n']}, "
            f"hit {_pct(s['hit'],1)}) → {_edge_word(s, baseline[h])}")
    return f"**{title}** — " + "; ".join(parts) + "."


def render_report(frames: dict, study: dict, universe: Sequence[str],
                  horizons=HORIZONS) -> str:
    """The full markdown report (methodology → baseline → per-family
    tables → verdicts → caveats)."""
    baseline, fams = study["baseline"], study["families"]
    d = frames["dates"]
    n_pool = int(baseline_mask(frames).to_numpy().sum())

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
        "## Methodology",
        "",
        "- For each ticker-week with valid metrics, forward returns "
        "`ret_h = Close[t+h]/Close[t] − 1` on the weekly pivot grid; "
        "`excess_h = ret_h − SPY_ret_h`. Events within h weeks of "
        "2026-12-04 are skipped (NaN horizon masking).",
        "- Per signal × horizon: n events, mean/median absolute fwd "
        "return, mean/median excess fwd return, hit rate P(excess>0), "
        "excess std, rough t = mean/SE (cross-sectional; events are "
        "clustered — see caveats).",
        "- `dir` = long/short interpretation on the RAW excess-vs-SPY: "
        "**LONG**/**SHORT** when |t|≥2 in that direction, "
        "`long?`/`short?` when the sign is there but |t|<2.",
        "- Baseline = the same stats over ALL valid ticker-weeks — "
        "'holding a random universe ETF'. `Δexc`/`Δt` = signal mean "
        "excess minus baseline mean excess at the same horizon with a "
        "Welch-style t — the honest 'does the signal beat a random "
        "universe pick' number (the whole equal-weight pool trails "
        "cap-weighted SPY, so a negative raw t alone proves nothing "
        "about signal quality).",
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
            f"| {_pct(s['exc_med'])} | {_pct(s['exc_std'])} "
            f"| {_pct(s['hit'], 1)} | {_num(s['t'])} |")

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
    res = fams["residence"]
    trans = fams["transitions"]
    L += [
        "",
        "## VERDICT — per signal family",
        "",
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
            ["heading → NE (↗)", "heading → SW (↙)"], h=1),
        "- " + _verdict_simple(
            "Quadrant residence", res, baseline,
            ["LEADING", "LAGGING", "IMPROVING", "WEAKENING"], h=1),
        "- " + _verdict_simple(
            "Velocity direction", fams["vel_dir"], baseline,
            ["ACCELERATING", "DECELERATING"], h=1),
        "- " + _verdict_simple(
            "LEADING persistence", fams["lead_buckets"], baseline,
            ["LEADING, lead_w 1–2", "LEADING, lead_w 3–6",
             "LEADING, lead_w 7+"], h=1),
        "",
    ]

    # Overall answer: best and worst signals by 4w differential Δt.
    flat = [(f"{fam}/{sig}", hs[4], _diff(hs[4], baseline[4]))
            for fam, sigs in fams.items() for sig, hs in sigs.items()
            if hs[4]["n"] >= MIN_N_REPORT
            and not np.isnan(_diff(hs[4], baseline[4])[1])]
    flat.sort(key=lambda x: x[2][1])
    if flat:
        worst_n, worst_s, worst_d = flat[0]
        best_n, best_s, best_d = flat[-1]
        L += [
            "**Overall** — best 4w signal-vs-baseline: "
            f"`{best_n}` Δ={_pct(best_d[0])} (Δt={_num(best_d[1])}, "
            f"n={best_s['n']}, raw exc {_pct(best_s['exc_mean'])}); "
            f"worst: `{worst_n}` Δ={_pct(worst_d[0])} "
            f"(Δt={_num(worst_d[1])}, n={worst_s['n']}, raw exc "
            f"{_pct(worst_s['exc_mean'])}). "
            "See caveats before trusting any |t|: the effective "
            "independent-sample size is far smaller than n.",
            "",
        ]

    L += [
        "## Honest caveats",
        "",
        "- **Event clustering:** the same ticker generates consecutive "
        "events (a 6-week LEADING stay = 6 residence 'events'), and "
        "one market week contributes up to 99 correlated ticker-"
        "events.  n overstates the independent sample; t-stats are "
        "optimistic — treat |t|≥2 as a soft screen, not proof.",
        "- **Multiple testing:** ~35 signals × 3 horizons ≈ 100 t-"
        "stats.  A few |t|≥2 readings are expected by chance alone "
        "(Bonferroni α ≈ 0.0005 → |t|≳3.5 for a real claim).",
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
