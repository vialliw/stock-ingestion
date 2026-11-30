"""
=============================================================================
RRA-PORT-T2 — rule-space calibration for the 130/30 RRG portfolio
=============================================================================

Exhaustive discrete grid search over the rule space defined in
``docs/enhancements/rrg_portfolio_design.md`` v2.2 (Decision 2 —
"Rule calibration + backtest"; Decisions confirmed Q6 "full rule
space, parsimony-biased, train/validate split reported").

* **Reuses the engine.**  All metric, rules-engine, cost-model and
  backtest machinery comes from ``scripts/rrg_portfolio.py`` — the
  sweep is a parameter scan through its calibration hooks
  (``feat_map`` / ``score_frames`` / breadth term), not a second
  implementation.
* **Evaluation window:** 2026-01-02 -> latest clean weekly date
  (~48 weekly obs, computed from ``weekly_close`` only — Jan–Apr has
  no prompt JSONs, which the design explicitly allows).
* **Split:** train = Jan–Aug 2026, validate = Sep–Nov 2026.  The grid
  is scored on TRAIN only; the validate window is a holdout reported
  for the top-k + the chosen set — the fit's fragility is the point of
  the exercise.
* **Objective:** net-of-cost Sharpe of the weekly series (IBKR Pro
  Fixed cost model, same as the engine), tiebroken by |maxDD| sanity
  then turnover.  Excess-vs-SPY Sharpe is reported alongside.
* **Parsimony bias:** among combos within ``SHARPE_TIE_BAND`` of the
  best train Sharpe, prefer the fewest effective/non-conventional
  params — the report conventions (deadband 1.0, the ↙-bar) count as
  zero-cost; momentum-cross entries, consistency rank terms,
  hysteresis, non-default patience/window and the breadth term each
  count +1.
* **Breadth term** (default-off trainable option): scored as a
  post-check on the top-``BREADTH_RECHECK_TOP`` train performers —
  same "keep only if net Sharpe improves" logic the design applies to
  the momentum-cross entries.  A full grid axis would double runtime
  for a term that almost never earns its keep; flagged for the
  challenger.
* **Outputs:** ``docs/rra/portfolio_rules.yaml`` rewritten with the
  fitted params + ``version`` + ``calibrated_through`` + the carried
  forward costs block; ``docs/rra/portfolio_calibration.md`` with the
  grid results, top-k, chosen params, split performance and overfit
  framing.
* **Seed baseline (F2 fix, RRG-PORT-T3):** the ``seed-0.1``
  comparison row is evaluated on a FROZEN copy of the T1 seed rules
  embedded below (``SEED_01_YAML``) — the on-disk rules.yaml is the
  fitted ``cal-*`` set once T2 has run, so scoring ``base_rules``
  would silently relabel cal-1.0 stats as ``seed-0.1``.

CLI::

    python scripts/rrg_portfolio_calibrate.py [--n-jobs N] [--top-k K]
        [--train-end YYYY-MM-DD] [--rules PATH] [--no-write]
        [--max-combos N]

~48 weekly observations is a tiny sample — results are illustrative;
re-fit cadence is quarterly per the design.

Author: stock-ingestion RRG-PORT-T2
=============================================================================
"""

from __future__ import annotations

import argparse
import copy
import itertools
import os
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Optional, Sequence

# Repo-root + scripts-dir on sys.path regardless of caller cwd —
# same header as scripts/rrg_portfolio.py.
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _REPO_ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Cap BLAS thread pools BEFORE numpy loads: the grid is process-parallel
# and CPU-bound — BLAS thread oversubscription only thrashes cores.
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

import rrg_portfolio as rp  # noqa: E402
from rrg_dashboard import RRG_PRESETS  # noqa: E402

DOCS_RRA = Path(_REPO_ROOT) / "docs" / "rra"
CALIBRATION_MD = DOCS_RRA / "portfolio_calibration.md"

EVAL_START = date(2026, 1, 2)          # design: eval window = Jan-2026 -> latest
TRAIN_END = date(2026, 8, 31)          # train Jan-Aug; validate Sep-Nov
BREADTH_THETA = 0.55                   # LAGGING-share threshold when breadth on
BREADTH_RECHECK_TOP = 50               # train leaders re-scored with breadth on
SHARPE_TIE_BAND = 0.10                 # parsimony band around best train Sharpe
TOP_K = 15                             # rows shown / re-scored on validate+full
VERSION = "cal-1.0"

# Frozen seed-0.1 rule book — verbatim copy of
# docs/rra/portfolio_rules.yaml at the T1 impl commit (git show
# 93084d8:docs/rra/portfolio_rules.yaml).  Embedded (not re-read from
# disk or git) so the seed-baseline row in portfolio_calibration.md is
# always scored on the REAL seed params: the on-disk file is rewritten
# to the fitted cal-* set by this script, and scoring base_rules
# mislabels cal stats as "seed-0.1" (challenger-C finding F2).
SEED_01_YAML = """\
version: seed-0.1
calibrated_through: null
nav_start: 100000.0

params:
  long_seats: 10
  short_seats: 5
  long_seat_base: 0.10
  long_seat_per_short: 0.006
  short_seat_pct: 0.06
  bearish_sma_weeks: 30
  breadth_enabled: false
  breadth_lagging_threshold: 0.55
  entries:
    long_ratio_cross_ge100: true
    long_momentum_cross_ge100: false
    short_ratio_cross_lt100: true
    short_momentum_cross_lt100: false
    long_heading_allow: [NE, SE]
    short_heading_allow: [SW]
    min_cross_depth: 0.0
  exits:
    long_ratio_below100: true
    long_exit_heading: SW
    short_ratio_ge100: true
    short_squeeze_heading: NE
    squeeze_weeks_m: 1
    rank_decay_weeks_n: 2
    long_rank_band: 5
    short_rank_band: 2
  rank:
    w_velocity: 1.0
    w_consistency: 0.0
    hysteresis_delta: 0.5

costs:
  model: ibkr_pro_fixed
  commission_per_share: 0.005
  min_commission: 1.00
  max_pct_of_trade: 0.01
  slippage_bps: 5.0
  short_borrow_bps_annual: 50.0

regime_overrides: {}

families:
  energy_broad:        [XLE, VDE, IEO]
  energy_ep_svcs:      [XOP, FCG, XES]
  broad_commodity:     [BCD, COMT, DBC, FTGC]
  ag_commodities:      [CANE, CORN, SOYB, WEAT]
  precious_metals:     [GLD, SLV, GDX]
  industrial_metals:   [COPX, DBB, SLX, XME]
  strategic_metals:    [BATT, LIT, REMX]
  clean_energy:        [ICLN, PBW, QCLN, SMOG, TAN]
  broad_tech_growth:   [IWF, QQQ, XLK]
  healthcare_broad:    [VHT, XLV]
  biotech:             [IBB, XBI]
  financials_broad:    [IYF, XLF]
  banks_capital_mkts:  [IAI, KRE]
  reits:               [IYR, SCHH]
  industrials_infra:   [IFRA, XLI]
  transports:          [IYT, XTN]
  us_value_broad:      [IWD, VTV]
  us_sm_mid_value:     [VOE, VBR]
  us_dividend_quality: [SCHD, VIG]
  us_small_growth:     [VBK, VOT]
  hy_credit:           [HYG, JNK]
  intl_developed:      [EFA, VGK, VXUS]
"""


def load_seed_rules() -> dict:
    """Parse the frozen SEED_01_YAML baseline (minimal sanity checks —
    full engine validation happens inside run_backtest)."""
    rules = yaml.safe_load(SEED_01_YAML)
    if not isinstance(rules, dict) or "params" not in rules:
        raise ValueError("embedded SEED_01_YAML failed to parse")
    return rules

# Heading-allow presets.  "report" = the reports' own conventions:
# longs reject ↙ (SW), shorts require ↙.  "unfiltered" = no confirm
# filter on either side.
HEADING_MODES = {
    "report": (["NE", "SE"], ["SW"]),
    "unfiltered": (["NE", "SE", "NW", "SW"], ["NE", "SE", "NW", "SW"]),
}

# The discrete rule space (design Q6 "full rule space").  Every axis is
# exhaustive over the listed values — 4·2·2·3·2·2·2·2 = 768 combos,
# scored on the train window.  The breadth term (default-off trainable
# option) is handled as a post-check on the train leaders — see the
# module docstring.
GRID = {
    "long_mom": [False, True],                 # +momentum-cross long entry
    "short_mom": [False, True],                # +momentum-cross short entry
    "heading_mode": list(HEADING_MODES),       # confirm filter sets
    "min_cross_depth": [0.0, 1.0],             # deadband d (reports use 1.0)
    "rank_weights": [(1.0, 0.0), (1.0, 0.05), (0.0, 1.0)],  # (w_v, w_c)
    "hysteresis_delta": [0.0, 0.5],            # incumbent hysteresis δ
    "rank_decay_weeks_n": [1, 2],              # patience N
    "squeeze_weeks_m": [1, 2],                 # patience M
    "bearish_sma_weeks": [20, 30],             # regime window w
}


# ------------------------------------------------------------------
# Grid enumeration + param mapping
# ------------------------------------------------------------------


def grid_combos(grid: Optional[dict] = None) -> list:
    """Exhaustive enumeration of the discrete rule space — one dict
    per combo, deterministic product order."""
    g = grid or GRID
    keys = list(g)
    return [dict(zip(keys, vals))
            for vals in itertools.product(*(g[k] for k in keys))]


def combo_to_rules(base_rules: dict, combo: dict) -> dict:
    """Deep-copy ``base_rules`` and patch every tuned param from the
    combo.  Untuned params (seat sizes, bands, fixed exits, costs,
    families, overrides) carry over verbatim."""
    rules = copy.deepcopy(base_rules)
    p = rules["params"]
    ent, ext, rk = p["entries"], p["exits"], p["rank"]
    ent["long_momentum_cross_ge100"] = bool(combo["long_mom"])
    ent["short_momentum_cross_lt100"] = bool(combo["short_mom"])
    l_allow, s_allow = HEADING_MODES[combo["heading_mode"]]
    ent["long_heading_allow"] = list(l_allow)
    ent["short_heading_allow"] = list(s_allow)
    ent["min_cross_depth"] = float(combo["min_cross_depth"])
    rk["w_velocity"], rk["w_consistency"] = (
        float(combo["rank_weights"][0]), float(combo["rank_weights"][1]))
    rk["hysteresis_delta"] = float(combo["hysteresis_delta"])
    ext["rank_decay_weeks_n"] = int(combo["rank_decay_weeks_n"])
    ext["squeeze_weeks_m"] = int(combo["squeeze_weeks_m"])
    p["bearish_sma_weeks"] = int(combo["bearish_sma_weeks"])
    p["breadth_enabled"] = bool(combo.get("breadth_enabled", False))
    p["breadth_lagging_threshold"] = float(BREADTH_THETA)
    return rules


def effective_params(combo: dict) -> int:
    """Parsimony cost — count of effective/non-conventional params.

    Zero-cost conventions: deadband 1.0 and the ↙-bar (report
    conventions), momentum entries off, velocity-only ranking, no
    hysteresis, seed patience N=2/M=1, 30-week regime SMA, breadth off.
    """
    return int(sum([
        bool(combo["long_mom"]), bool(combo["short_mom"]),
        combo["heading_mode"] != "report",
        combo["min_cross_depth"] != 1.0,
        combo["rank_weights"][1] != 0.0,
        combo["hysteresis_delta"] != 0.0,
        combo["rank_decay_weeks_n"] != 2,
        combo["squeeze_weeks_m"] != 1,
        combo["bearish_sma_weeks"] != 30,
        bool(combo.get("breadth_enabled", False)),
    ]))


def combo_label(combo: dict) -> str:
    wv, wc = combo["rank_weights"]
    return (f"momL={int(combo['long_mom'])} momS={int(combo['short_mom'])} "
            f"hd={combo['heading_mode']} d={combo['min_cross_depth']} "
            f"w=({wv:g},{wc:g}) dlt={combo['hysteresis_delta']:g} "
            f"N={combo['rank_decay_weeks_n']} M={combo['squeeze_weeks_m']} "
            f"sma={combo['bearish_sma_weeks']} "
            f"br={int(combo.get('breadth_enabled', False))}")


# ------------------------------------------------------------------
# Per-combo evaluation (engine machinery only)
# ------------------------------------------------------------------

_CTX = None  # worker-local eval context (set by _init_worker)


def eval_stats(res: dict) -> dict:
    """Compact stats row for one backtest result: the book's net
    series + SPY context + excess-vs-SPY Sharpe (secondary, reported)."""
    s = res["stats"]["rra_130_30_net"]
    spy = res["stats"]["spy_100"]
    rets = [w["ret_net"] for w in res["weeks"] if w["ret_net"] is not None]
    spyr = [w["ret_spy"] for w in res["weeks"] if w["ret_spy"] is not None]
    ex = pd.Series(rets, dtype=float) - pd.Series(spyr, dtype=float)
    ir = (float(ex.mean() / ex.std(ddof=1) * np.sqrt(52))
          if len(ex) > 1 and ex.std(ddof=1) > 0 else 0.0)
    return {
        "n_intervals": s["n_intervals"],
        "sharpe": s["sharpe"],
        "excess_sharpe_vs_spy": round(ir, 3),
        "cum_return": s["cum_return"],
        "ann_return": s["ann_return"],
        "ann_vol": s["ann_vol"],
        "max_drawdown": s["max_drawdown"],
        "hit_rate_vs_spy": s["hit_rate_vs_spy"],
        "avg_turnover_per_rebal": s["avg_turnover_per_rebal"],
        "avg_long_seats": s["avg_long_seats"],
        "avg_short_seats": s["avg_short_seats"],
        "cost_drag_total": s["cost_drag_total"],
        "spy_sharpe": spy["sharpe"],
        "spy_cum_return": spy["cum_return"],
    }


def _init_worker(pivot, frames, raw_pivot, base_rules, eval_dates):
    """Build the worker-local context once: price/metric data plus the
    per-date feature-frame cache (the engine's feat_map hook)."""
    global _CTX
    feat_map = {t: rp.build_features(frames, t)
                for t in eval_dates}  # justified: per-date frame construction — a dict build, not a transform; the frames themselves are vectorized upstream.
    _CTX = {"pivot": pivot, "frames": frames, "raw": raw_pivot,
            "base": base_rules, "dates": list(eval_dates),
            "feat_map": feat_map}


def _eval_combo(combo: dict) -> dict:
    """One grid point: patch params -> vectorized score frames ->
    engine run_backtest -> compact stats.  Deterministic."""
    ctx = _CTX
    rules = combo_to_rules(ctx["base"], combo)
    sf = rp.compute_score_frames(ctx["frames"], *combo["rank_weights"])
    res = rp.run_backtest(ctx["pivot"], ctx["frames"], ctx["dates"],
                          rules, raw_pivot=ctx["raw"],
                          feat_map=ctx["feat_map"], score_frames=sf)
    return {"combo": combo, "stats": eval_stats(res),
            "eff": effective_params(combo)}


def run_grid(combos: Sequence[dict], pivot, frames, raw_pivot,
             base_rules: dict, eval_dates: Sequence,
             n_jobs: int = 1, progress: bool = False) -> list:
    """Score every combo on ``eval_dates``.  Parallel across workers
    (spawn; each worker rebuilds the same cached context — results are
    identical to the sequential path, ``imap`` preserves combo order)."""
    if n_jobs and n_jobs > 1:
        import multiprocessing as mp
        rows = []
        with mp.Pool(processes=n_jobs, initializer=_init_worker,
                     initargs=(pivot, frames, raw_pivot, base_rules,
                               list(eval_dates))) as pool:
            for i, row in enumerate(
                    pool.imap(_eval_combo, combos, chunksize=8)):
                rows.append(row)
                if progress and (i + 1) % 512 == 0:
                    print(f"  ... {i + 1}/{len(combos)} combos scored",
                          flush=True)
        return rows
    _init_worker(pivot, frames, raw_pivot, base_rules, eval_dates)
    rows = []
    for i, c in enumerate(combos):  # justified: sequential fallback — each eval is an independent state-machine backtest, not a transform.
        rows.append(_eval_combo(c))
        if progress and (i + 1) % 256 == 0:
            print(f"  ... {i + 1}/{len(combos)} combos scored", flush=True)
    return rows


# ------------------------------------------------------------------
# Objective + selection
# ------------------------------------------------------------------


def objective_key(row: dict) -> tuple:
    """Net-Sharpe primary; |maxDD| sanity then turnover as tiebreaks."""
    s = row["stats"]
    return (-s["sharpe"], abs(s["max_drawdown"]),
            s["avg_turnover_per_rebal"])


def rank_rows(rows: Sequence[dict]) -> list:
    return sorted(rows, key=objective_key)


def choose(rows_sorted: Sequence[dict],
           band: float = SHARPE_TIE_BAND) -> tuple:
    """Parsimony-biased pick: among combos within ``band`` Sharpe of
    the train best, choose the fewest effective params; residual ties
    fall back to the objective order.  Returns (chosen, near_set)."""
    best = rows_sorted[0]["stats"]["sharpe"]
    near = [r for r in rows_sorted if r["stats"]["sharpe"] >= best - band]
    chosen = min(near, key=lambda r: (r["eff"], objective_key(r)))
    return chosen, near


# ------------------------------------------------------------------
# Artifact writers
# ------------------------------------------------------------------


def write_rules_yaml(path: os.PathLike | str, base_rules: dict,
                     chosen: dict, calibrated_through: str,
                     version: str) -> dict:
    """Rewrite the rule book: fitted params + version +
    calibrated_through; costs block + families + regime_overrides
    carried forward verbatim from ``base_rules``."""
    rules = combo_to_rules(base_rules, chosen)
    rules["version"] = version
    rules["calibrated_through"] = calibrated_through
    p = rules["params"]
    header = (
        "# =============================================================================\n"
        "# RRA-PORT rule book — docs/enhancements/rrg_portfolio_design.md v2.2\n"
        "# =============================================================================\n"
        f"# CALIBRATED parameter set (RRG-PORT-T2 exhaustive grid, train\n"
        f"# 2026-01-02..{TRAIN_END.isoformat()}, validate Sep-Nov 2026).\n"
        "# Grid search details + split performance: portfolio_calibration.md.\n"
        "# Downstream consumers key off `version`.\n"
    )
    body = yaml.safe_dump(rules, sort_keys=False, default_flow_style=False,
                          allow_unicode=True)
    Path(path).write_text(header + body, encoding="utf-8")
    return rules


def _fmt_params_block(rules: dict) -> str:
    """The params stanza rendered as a fenced yaml block for the md."""
    return "```yaml\n" + yaml.safe_dump(
        {"params": rules["params"]}, sort_keys=False,
        default_flow_style=False) + "```"


def _row_line(rank: int, row: dict) -> str:
    tr = row["stats"]
    va = row.get("validate") or {}
    fu = row.get("full") or {}
    return (f"| {rank} | `{combo_label(row['combo'])}` "
            f"| {row['eff']} | {tr['sharpe']:.2f} | {tr['cum_return']:.1%} "
            f"| {tr['max_drawdown']:.1%} | {tr['avg_turnover_per_rebal']:.0%} "
            f"| {va.get('sharpe', float('nan')):.2f} "
            f"| {va.get('cum_return', float('nan')):.1%} "
            f"| {fu.get('sharpe', float('nan')):.2f} "
            f"| {fu.get('cum_return', float('nan')):.1%} |")


def write_calibration_md(path: os.PathLike | str, ctx: dict) -> None:
    """Grid results, chosen params, train/validate split performance
    and the honest overfit framing."""
    rows, top = ctx["rows_sorted"], ctx["top"]
    chosen, seed, spy = ctx["chosen"], ctx["seed"], ctx["spy"]
    lines = [
        "# RRA-PORT Rule Calibration — `portfolio_calibration.md`",
        "",
        f"Generated: {datetime.now().isoformat(timespec='seconds')} · "
        f"rules version `{ctx['version']}` · "
        f"calibrated_through `{ctx['calibrated_through']}`",
        "",
        "Internal doc. Engine: `scripts/rrg_portfolio.py` — the sweep "
        "reuses its exact metric/rules/cost/backtest machinery via the "
        "calibration hooks (no duplicated backtest code).",
        "",
        "## Protocol",
        "",
        f"- Evaluation window: **{ctx['eval_first']} → {ctx['eval_last']}** "
        f"({ctx['n_eval']} weekly obs, {ctx['n_eval'] - 1} intervals) — "
        "metrics computed from `weekly_close` only (Jan–Apr has no "
        "prompt JSONs; allowed by design §Decision 2).",
        f"- **Train** {ctx['train_first']} → {ctx['train_last']} "
        f"({ctx['n_train']} wks) · **validate** {ctx['val_first']} → "
        f"{ctx['val_last']} ({ctx['n_val']} wks). Grid scored on train "
        "only; validate is a holdout.",
        "- Objective: **net-of-cost Sharpe** (weekly, IBKR Pro Fixed "
        "costs), tiebreak |maxDD| then turnover; excess-vs-SPY Sharpe "
        "reported alongside.",
        f"- Parsimony: within {SHARPE_TIE_BAND:.2f} Sharpe of the train "
        "best, prefer fewest effective params — report conventions "
        "(deadband 1.0, ↙-bar) and seed defaults count as zero-cost.",
        f"- Grid: **{ctx['n_grid']} exhaustive combos** over the "
        "discrete rule space below; execution = signal-Friday-close. "
        f"Breadth term post-checked on the top-{BREADTH_RECHECK_TOP} "
        "train leaders (default-off trainable option).",
        "- **Selection-bias disclosure (breadth post-check):** the "
        f"br=1 variants are scored ONLY on the top-{BREADTH_RECHECK_TOP} "
        "train leaders — conditioning on already-good params biases the "
        "chosen set toward breadth-on. A non-breadth combo with a "
        "slightly lower train Sharpe cannot compete even if it would "
        "have validated better; read every `br=1` row with that caveat.",
        f"- **Seed baseline:** the `{ctx['seed_label']}` row is scored "
        "on a frozen copy of the T1 seed rules embedded in the "
        "calibrator — NOT on the current rules.yaml (which IS the "
        "fitted set once T2 has run).",
        "",
        "## Grid axes",
        "",
        "| dim | values |",
        "|---|---|",
        f"| long momentum-cross entry | {GRID['long_mom']} |",
        f"| short momentum-cross entry | {GRID['short_mom']} |",
        f"| heading-confirm mode | {GRID['heading_mode']} "
        "(report = L[NE,SE]/S[SW], unfiltered = all) |",
        f"| min cross depth (deadband d) | {GRID['min_cross_depth']} |",
        f"| rank weights (w_v, w_c) | {GRID['rank_weights']} |",
        f"| hysteresis δ | {GRID['hysteresis_delta']} |",
        f"| rank-decay patience N | {GRID['rank_decay_weeks_n']} |",
        f"| squeeze patience M | {GRID['squeeze_weeks_m']} |",
        f"| bearish SMA window w | {GRID['bearish_sma_weeks']} |",
        f"| breadth term (LAGGING share ≥ {BREADTH_THETA}, OR with SMA) "
        f"| off-grid: post-check on top-{BREADTH_RECHECK_TOP} train "
        "leaders only |",
        "",
        f"## Top-{len(top)} by objective (train)",
        "",
        "| # | params | eff | train Sharpe | train cum | maxDD | "
        "turn | val Sharpe | val cum | full Sharpe | full cum |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(top):  # justified: ≤top-k markdown row assembly — string formatting per record.
        lines.append(_row_line(i + 1, r))
    tr, va, fu = (chosen["stats"], chosen.get("validate") or {},
                  chosen.get("full") or {})
    lines += [
        "",
        f"## Chosen parameters — `{ctx['version']}`",
        "",
        f"`{combo_label(chosen['combo'])}` — effective-params cost "
        f"{chosen['eff']} (parsimony pick within "
        f"{SHARPE_TIE_BAND:.2f} of train-best Sharpe "
        f"{ctx['best_sharpe']:.2f}; {ctx['n_near']} combos in band).",
        "",
        _fmt_params_block(ctx["fitted_rules"]),
        "",
        "## Split performance",
        "",
        "| series | window | Sharpe | cum | ann | vol | maxDD | "
        "hit vs SPY | turnover | cost drag |",
        "|---|---|---|---|---|---|---|---|---|---|",
        _split_row("chosen", "train", tr),
        _split_row("chosen", "validate", va),
        _split_row("chosen", "full", fu),
        _split_row(ctx["seed_label"], "train", seed["stats"]),
        _split_row(ctx["seed_label"], "validate",
                   seed.get("validate") or {}),
        _split_row(ctx["seed_label"], "full", seed.get("full") or {}),
        _split_row("SPY 100%", "train", spy["train"]),
        _split_row("SPY 100%", "validate", spy["validate"]),
        _split_row("SPY 100%", "full", spy["full"]),
        "",
        "## Fragility & overfit framing",
        "",
    ]
    lines += ctx["notes"]
    lines += [
        "",
        "## Caveats",
        "",
        f"- ~{ctx['n_eval']} weekly observations total "
        f"(train {ctx['n_train']}, validate {ctx['n_val']}) — a tiny "
        "sample; every number above is illustrative, not a forecast.",
        "- Same-bar Friday-close execution (lookahead-free, mildly "
        "optimistic vs Monday execution — disclosed in the design).",
        "- Breadth term uses OR semantics with the SMA flag (either "
        "signal parks in SGOV); threshold fixed at "
        f"{BREADTH_THETA} when enabled.",
        "- Short borrow 50 bps assumes general-collateral liquidity; "
        "HTB risk disclosed, not modeled.",
        "- Re-fit cadence: quarterly (or on challenger-flagged 4-week "
        "degradation) per design; `version` bumps each re-fit.",
        "",
    ]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def _split_row(name: str, window: str, s: dict) -> str:
    if not s:
        return f"| {name} | {window} | — | — | — | — | — | — | — | — |"
    to = (f"{s['avg_turnover_per_rebal']:.0%}"
          if "avg_turnover_per_rebal" in s else "—")
    cd = (f"${s['cost_drag_total']:,.0f}"
          if "cost_drag_total" in s else "—")
    return (f"| {name} | {window} | {s['sharpe']:.2f} "
            f"| {s['cum_return']:.1%} | {s['ann_return']:.1%} "
            f"| {s['ann_vol']:.1%} | {s['max_drawdown']:.1%} "
            f"| {s['hit_rate_vs_spy']:.0%} | {to} | {cd} |")


# ------------------------------------------------------------------
# Fragility notes (computed from the results, not hand-waved)
# ------------------------------------------------------------------


def _fragility_notes(chosen: dict, rows_sorted: Sequence[dict],
                     top: Sequence[dict], spy: dict) -> list:
    """Overfit framing: train→validate decay of the chosen set and the
    top-k cohort, plus which axes mattered."""
    tr_s = chosen["stats"]["sharpe"]
    va = chosen.get("validate") or {}
    notes = []
    if va:
        gap = tr_s - va["sharpe"]
        notes.append(
            f"- **Train→validate gap:** chosen set Sharpe {tr_s:.2f} "
            f"(train) → {va['sharpe']:.2f} (validate), a gap of "
            f"{gap:+.2f} — expect live performance nearer the validate "
            "column than the train column.")
    decays = [
        r["stats"]["sharpe"] - (r.get("validate") or {}).get("sharpe", 0.0)
        for r in top if r.get("validate")
    ]
    if decays:
        notes.append(
            f"- Top-{len(top)} cohort mean train→validate Sharpe "
            f"decay: {float(np.mean(decays)):+.2f} — the grid's best "
            "regions are partly noise-mined, as expected at ~48 obs.")
    for window in ("train", "validate"):
        s = spy[window]
        notes.append(
            f"- SPY benchmark ({window}): Sharpe {s['sharpe']:.2f}, "
            f"cum {s['cum_return']:.1%}, maxDD {s['max_drawdown']:.1%}.")
    # Which axes separated winners from losers?  Compare eff-param
    # usage in top vs the full field.
    axes = list(GRID) + ["breadth_enabled(post-check)"]
    mean_eff_top = float(np.mean([r["eff"] for r in top])) if top else 0.0
    mean_eff_all = float(np.mean([r["eff"] for r in rows_sorted]))
    notes.append(
        f"- Parsimony check: mean effective-params cost in top-"
        f"{len(top)} = {mean_eff_top:.1f} vs field {mean_eff_all:.1f}; "
        f"chosen = {chosen['eff']}.")
    notes.append(
        f"- Axes swept: {', '.join(axes)} — see top-{len(top)} table "
        "for which values recur among winners.")
    return notes


# ------------------------------------------------------------------
# CLI
# ------------------------------------------------------------------


def _spy_stats(res: dict) -> dict:
    s = res["stats"]["spy_100"]
    return {k: s[k] for k in
            ("sharpe", "cum_return", "ann_return", "ann_vol",
             "max_drawdown", "hit_rate_vs_spy")}


def _eval_rules(rules: dict, ctx: dict) -> dict:
    """Re-score one rules dict inside an already-built ctx — used for
    top-k/seed re-eval on validate + full windows."""
    sf = rp.compute_score_frames(ctx["frames"],
                                 rules["params"]["rank"]["w_velocity"],
                                 rules["params"]["rank"]["w_consistency"])
    res = rp.run_backtest(ctx["pivot"], ctx["frames"], ctx["dates"],
                          rules, raw_pivot=ctx["raw"],
                          feat_map=ctx["feat_map"], score_frames=sf)
    return {"stats": eval_stats(res), "spy": _spy_stats(res)}


def _rescore(row: dict, windows: dict) -> None:
    """Attach validate/full stats to a scored row (its combo -> rules)."""
    for name, ctx in windows.items():
        rules = combo_to_rules(ctx["base"], row["combo"])
        out = _eval_rules(rules, ctx)
        row[name] = out["stats"]
        row[f"{name}_spy"] = out["spy"]


def _make_ctx(pivot, frames, raw_pivot, base_rules, eval_dates) -> dict:
    """In-process eval context for re-scoring (mirrors _init_worker)."""
    feat_map = {t: rp.build_features(frames, t)
                for t in eval_dates}  # justified: per-date frame construction — a dict build, not a transform.
    return {"pivot": pivot, "frames": frames, "raw": raw_pivot,
            "base": base_rules, "dates": list(eval_dates),
            "feat_map": feat_map}


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(
        description="RRA-PORT-T2: exhaustive rule-space grid -> fitted "
                    "portfolio_rules.yaml + portfolio_calibration.md.")
    parser.add_argument("--rules", default=str(rp.DEFAULT_RULES_PATH),
                        help="seed rules YAML (costs/families carried forward)")
    parser.add_argument("--train-end", default=TRAIN_END.isoformat(),
                        help="last date of the train window (validate = after)")
    parser.add_argument("--n-jobs", type=int,
                        default=min(8, os.cpu_count() or 4),
                        help="worker processes for the grid (1 = sequential)")
    parser.add_argument("--top-k", type=int, default=TOP_K,
                        help="rows reported + re-scored on validate/full")
    parser.add_argument("--max-combos", type=int, default=None,
                        help="truncate the grid (smoke runs only)")
    parser.add_argument("--no-write", action="store_true",
                        help="score + print; do not rewrite artifacts")
    args = parser.parse_args(argv)

    train_end = date.fromisoformat(args.train_end)
    base_rules = rp.load_rules(args.rules)
    base_version = base_rules.get("version")
    # F2: the seed baseline is scored on the FROZEN seed-0.1 rules —
    # base_rules is the fitted cal-* set once T2 has run, not a seed.
    seed_rules = load_seed_rules()
    seed_label = str(seed_rules.get("version") or "seed-0.1")

    print("RRA-PORT-T2 calibration")
    print(f"  base rules: {args.rules} (version {base_version})")
    print(f"  seed baseline: frozen SEED_01_YAML ({seed_label})")
    df, pivot, raw_pivot = rp._load_prices(EVAL_START)
    universe = rp.build_universe()
    frames = rp.compute_metric_frames(
        pivot, universe, rp.BENCHMARK, RRG_PRESETS["ETFs"]["period"])
    all_eval = [d for d in frames["dates"] if d.date() >= EVAL_START]
    train_dates = [d for d in all_eval if d.date() <= train_end]
    val_dates = [d for d in all_eval if d.date() > train_end]
    if len(train_dates) < 5 or len(val_dates) < 2:
        raise ValueError(
            f"split too small: {len(train_dates)} train / "
            f"{len(val_dates)} validate eval dates")
    print(f"  eval window: {all_eval[0].date()} -> {all_eval[-1].date()} "
          f"({len(all_eval)} wks) | train {len(train_dates)} "
          f"| validate {len(val_dates)}")

    combos = grid_combos()
    if args.max_combos:
        combos = combos[: args.max_combos]
    print(f"  grid: {len(combos)} combos, n_jobs={args.n_jobs}")

    rows = rank_rows(run_grid(combos, pivot, frames, raw_pivot,
                              base_rules, train_dates,
                              n_jobs=args.n_jobs, progress=True))

    # Breadth post-check (trainable option, default-off): re-score the
    # train leaders with the LAGGING-breadth term enabled, merge into
    # the ranking.  Keep-only-if-it-improves, same as the design's
    # momentum-cross gate.
    leaders = rows[:BREADTH_RECHECK_TOP]
    bcombos = []
    for r in leaders:  # justified: ≤BREADTH_RECHECK_TOP rows; breadth-variant construction per row.
        c = dict(r["combo"])
        c["breadth_enabled"] = True
        bcombos.append(c)
    print(f"  breadth post-check: {len(bcombos)} leader variants")
    brows = run_grid(bcombos, pivot, frames, raw_pivot,
                     base_rules, train_dates,
                     n_jobs=args.n_jobs, progress=True)
    rows = rank_rows(rows + brows)
    chosen, near = choose(rows)

    # Re-score top-k + chosen + seed on validate and full windows.
    ctx_val = _make_ctx(pivot, frames, raw_pivot, base_rules, val_dates)
    ctx_full = _make_ctx(pivot, frames, raw_pivot, base_rules, all_eval)
    windows = {"validate": ctx_val, "full": ctx_full}
    top = rows[: args.top_k]
    seen = set()
    for r in top:  # justified: ≤top-k rows; each re-score is a full backtest on two more windows.
        _rescore(r, windows)
        seen.add(id(r))
    if id(chosen) not in seen:
        _rescore(chosen, windows)
    seed_eval = {}
    for name, ctx in windows.items():  # justified: 2 windows; seed baseline re-scored per window.
        out = _eval_rules(seed_rules, ctx)
        seed_eval[name] = out["stats"]
        seed_eval[f"{name}_spy"] = out["spy"]
    out = _eval_rules(seed_rules,
                      _make_ctx(pivot, frames, raw_pivot, base_rules,
                                train_dates))
    seed_row = {"stats": out["stats"], "validate": seed_eval["validate"],
                "full": seed_eval["full"]}
    spy = {"train": out["spy"], "validate": seed_eval["validate_spy"],
           "full": seed_eval["full_spy"]}

    calibrated_through = str(all_eval[-1].date())
    fitted_rules = combo_to_rules(base_rules, chosen["combo"])
    fitted_rules["version"] = VERSION
    fitted_rules["calibrated_through"] = calibrated_through

    ctx = {
        "rows_sorted": rows, "top": top, "chosen": chosen,
        "seed": seed_row, "seed_label": seed_label,
        "spy": spy, "fitted_rules": fitted_rules,
        "version": VERSION, "calibrated_through": calibrated_through,
        "eval_first": str(all_eval[0].date()),
        "eval_last": calibrated_through, "n_eval": len(all_eval),
        "train_first": str(train_dates[0].date()),
        "train_last": str(train_dates[-1].date()),
        "n_train": len(train_dates),
        "val_first": str(val_dates[0].date()),
        "val_last": str(val_dates[-1].date()), "n_val": len(val_dates),
        "best_sharpe": rows[0]["stats"]["sharpe"], "n_near": len(near),
        "n_grid": len(combos) + len(bcombos),
        "notes": _fragility_notes(chosen, rows, top, spy),
    }

    print("\n== objective top-5 (train) ==")
    for i, r in enumerate(top[:5]):  # justified: bounded 5-line console summary.
        s = r["stats"]
        print(f"  {i + 1}. sharpe {s['sharpe']:.2f} cum "
              f"{s['cum_return']:.1%} maxDD {s['max_drawdown']:.1%} "
              f"eff {r['eff']} | {combo_label(r['combo'])}")
    print(f"\nchosen (parsimony, eff={chosen['eff']}): "
          f"{combo_label(chosen['combo'])}")
    print(f"  train  sharpe {chosen['stats']['sharpe']:.2f} "
          f"cum {chosen['stats']['cum_return']:.1%}")
    if chosen.get("validate"):
        print(f"  valid  sharpe {chosen['validate']['sharpe']:.2f} "
              f"cum {chosen['validate']['cum_return']:.1%}")
    if chosen.get("full"):
        print(f"  full   sharpe {chosen['full']['sharpe']:.2f} "
              f"cum {chosen['full']['cum_return']:.1%}")

    if not args.no_write:
        write_rules_yaml(args.rules, base_rules, chosen["combo"],
                         calibrated_through, VERSION)
        write_calibration_md(CALIBRATION_MD, ctx)
        print(f"\nwrote {args.rules}")
        print(f"wrote {CALIBRATION_MD}")
    else:
        print("\n[no-write] artifacts unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
