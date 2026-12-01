"""
=============================================================================
RRA-PORT — 130/30 RRG rules-portfolio engine (design v2.2)
=============================================================================

Implements the RRA Portfolio Tracker engine per
``docs/enhancements/rrg_portfolio_design.md`` (v2.2, "Decisions
confirmed"):

* **Metrics replication** — the RRG series is recomputed from
  ``weekly_close`` via the VERBATIM ``compute_rrg`` /
  ``pivot_closes`` imports from ``scripts/rrg_dashboard.py``
  (rs = close/SPY_close; ``rs_ratio = 100 +
  rs.pct_change(14).rolling(3).mean()*100``; ``rs_momentum`` same on
  ``rs_ratio``; velocity = weekly euclidean Δ(ratio, momentum);
  heading = sign(Δratio, Δmomentum) with the zero-counts-positive
  convention; quadrant = sign(x−100)).  ``--check-metrics`` diffs the
  recomputed values against every field of the 29 dated
  ``*_analysis_prompt.json`` files within rounding tolerance.
* **Book mechanics** — ≤10 long seats, ≤5 short seats, proceeds-funded:
  each filled long seat gets ``10% + 0.6%·(#filled short seats)`` of
  NAV (long gross = 100% + short gross, never a margin loan); each
  short seat = 6% of NAV; unfilled short seats = 0; unfilled long
  seats are parked in SPY — or SGOV when the bearish-regime flag is on
  (SPY close < 30w SMA, ``w`` + Net-call override dates trainable via
  ``regime_overrides`` in the rules file).  Pre-IPO fallback: SGOV
  first prices 2020-06-05 — a bearish week with no SGOV quote parks
  the residual in SPY instead (flagged ``park_fallback:SGOV->SPY``).
* **Rules** — long entry on ``rs_ratio`` crossing ≥100 (alt:
  ``rs_momentum`` cross while ratio ≥100); exits on ratio <100 /
  heading ↙ (SW) / rank decay out of top-(10+band) for N weeks;
  shorts mirror (ratio <100 break or momentum <100 while ratio <100;
  exit on ratio ≥100 / ↗ (NE) squeeze for M weeks / rank decay);
  incumbent hysteresis δ (a challenger must outscore an incumbent by δ
  — implemented as an incumbent +δ score bonus); rank score =
  ``w_v·velocity_1w + w_c·consistency`` (shorts use the lag-consistency
  mirror + ``lag_w`` tiebreak); curated FAMILY dedup — one name per
  family per book and a family may never sit on both sides.
* **Cost model** — IBKR Pro Fixed: $0.005/share, min $1.00/order, cap
  1% of trade value; parameterized half-spread slippage (default
  5 bps/side); short borrow at parameterized annualized bps on short
  notional (default 50 bps).  Short-sale proceeds earn no interest.
* **Backtest** — weekly Friday-close rebalance over the dated report
  weeks (default: the 29 ``docs/rra`` report Fridays; ``--since``
  widens the window to every clean weekly date ≥ the date for the
  T2 calibrator).  Signal = same-bar Friday close execution
  (lookahead-free, mildly optimistic vs Monday execution — disclosed).
  Gross AND net NAV curves are stored; headline = net.

CLI::

    python scripts/rrg_portfolio.py --check-metrics [--since YYYY-MM-DD]
    python scripts/rrg_portfolio.py --rebuild [--since YYYY-MM-DD]
                                       [--rules PATH] [--dry-run]
                                       [--min-valid FRAC|N]
                                       [--out-stem STEM]

``--out-stem`` (RRG-PORT-T7) redirects the rebuild artifacts to
``<stem>.json``/``<stem>.md`` — a bare stem resolves under
``docs/rra`` — and ``--min-valid`` relaxes the clean index to weeks
with >= FRAC (fraction) or N (count) universe tickers carrying valid
metrics, matching the T6 calibrator's relaxed index.  Both default
off so the publish path (``--rebuild`` bare) stays byte-compatible.

Price data via Arrow Flight (``do_get`` JSON ``{"sql"}`` ticket
through ``report_app.fetch_dataframe`` — Flight first, direct
read-only DuckDB fallback).

Author: stock-ingestion RRG-PORT-T1
=============================================================================
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Sequence

# Repo-root + scripts-dir on sys.path regardless of caller cwd —
# same header as scripts/rrg_dashboard.py.
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _REPO_ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd
import yaml

import report_app
from rrg_dashboard import RRG_PRESETS, compute_rrg, pivot_closes
from src.config import PipelineConfig

_CONFIG_PATH = os.path.join(_REPO_ROOT, "src", "config.yaml")
DOCS_RRA = Path(_REPO_ROOT) / "docs" / "rra"
DEFAULT_RULES_PATH = DOCS_RRA / "portfolio_rules.yaml"
BACKTEST_JSON = DOCS_RRA / "portfolio_backtest.json"
PORTFOLIO_MD = DOCS_RRA / "portfolio.md"

BENCHMARK = "SPY"
# Tickers that may never occupy a rule-selected seat: the benchmark
# (not in the universe anyway) and the bearish-regime park proxy.
NO_SEAT = frozenset({"SPY", "SGOV"})

_TICKER_RE = re.compile(r"^[A-Z0-9.\-]+$")
_REPORT_RE = re.compile(
    r"Relative_Rotation_Dashboard_ETFs_(\d{4}-\d{2}-\d{2})_analysis_prompt\.json$"
)

# Tolerances for --check-metrics vs the prompt JSONs (round(x,2) /
# round(x,1) payloads plus float noise).
_TOL2 = 0.006
_TOL1 = 0.06

# Roughly one year of warm-up guarantees the 14+3+14+3-period RRG
# chain and the 30-week regime SMA are fully seeded before the first
# evaluation date (extra history is harmless — the math is causal).
_WARMUP_DAYS = 550

_HEADINGS = ("NE", "SE", "NW", "SW")
_QUADRANTS = ("LEADING", "WEAKENING", "LAGGING", "IMPROVING")


# ------------------------------------------------------------------
# Rules / config loading
# ------------------------------------------------------------------


def load_rules(path: os.PathLike | str) -> dict:
    """Load the rule book YAML.  Every key used downstream is
    validated here so a malformed file fails loudly (the pipeline
    contract is "degrade, don't fail" — the caller decides)."""
    rules = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(rules, dict):
        raise ValueError(f"rules file {path} did not parse to a mapping")
    for key in ("params", "costs", "families"):
        if key not in rules:
            raise ValueError(f"rules file {path} is missing '{key}'")
    params = rules["params"]
    for k in ("long_seats", "short_seats", "bearish_sma_weeks"):
        if not isinstance(params.get(k), int) or params[k] < 0:
            raise ValueError(f"rules params.{k} must be an int >= 0")
    exits = params.get("exits", {})
    for k in ("rank_decay_weeks_n", "squeeze_weeks_m",
              "long_rank_band", "short_rank_band"):
        if not isinstance(exits.get(k), int) or exits[k] < 0:
            raise ValueError(f"rules params.exits.{k} must be an int >= 0")
    for k in ("long_seat_base", "long_seat_per_short", "short_seat_pct"):
        if not isinstance(params.get(k), (int, float)) or params[k] < 0:
            raise ValueError(f"rules params.{k} must be numeric >= 0")
    if not isinstance(params["entries"].get("min_cross_depth"), (int, float)) \
            or params["entries"]["min_cross_depth"] < 0:
        raise ValueError("rules params.entries.min_cross_depth must be >= 0")
    for side in ("long", "short"):
        allow = params["entries"][f"{side}_heading_allow"]
        bad = [h for h in allow if h not in _HEADINGS]
        if bad:
            raise ValueError(f"rules entries.{side}_heading_allow: {bad}")
    fams = rules["families"]
    if not isinstance(fams, dict):
        raise ValueError("rules families must be a mapping name -> tickers")
    for name, members in fams.items():
        if not isinstance(members, list) or len(members) < 2:
            raise ValueError(f"family {name!r} needs >= 2 tickers")
        for t in members:  # justified: per-item input-validation raise — vectorization cannot apply to config checks.
            if not _TICKER_RE.fullmatch(str(t)):
                raise ValueError(f"bad ticker {t!r} in family {name!r}")
    return rules


def family_map(rules: dict) -> Dict[str, str]:
    """ticker -> family name (curated near-duplicate map)."""
    return {t: fam for fam, members in rules["families"].items() for t in members}


# ------------------------------------------------------------------
# Data access + RRG metric frames (verbatim compute_rrg replication)
# ------------------------------------------------------------------


def build_universe() -> list:
    """The report universe = ETFs preset tickers (99 names incl. SGOV;
    SGOV is metric-computed but seat-ineligible)."""
    return RRG_PRESETS["ETFs"]["tickers"].split(",")


def build_closes_sql(tickers: Sequence[str], start: str) -> str:
    for t in tickers:  # justified: per-item input-validation raise — vectorization cannot apply to SQL IN-list sanitization.
        if not _TICKER_RE.fullmatch(t):
            raise ValueError(f"Invalid ticker symbol for SQL IN-list: {t!r}")
    in_list = ",".join(f"'{t}'" for t in tickers)
    return (
        f'SELECT Date, Ticker, "Close" FROM weekly_close '
        f"WHERE Ticker IN ({in_list}) AND Date >= '{start}'"
    )


def fetch_closes(tickers: Sequence[str], start: str,
                 config: Optional[PipelineConfig] = None,
                 fetch_fn=None) -> pd.DataFrame:
    """Fetch long-form weekly closes (Date, Ticker, Close).  Flight
    do_get first via ``report_app.fetch_dataframe``; injectable for
    tests."""
    sql = build_closes_sql(tickers, start)
    if fetch_fn is not None:
        return fetch_fn(sql)
    if config is None:
        config = PipelineConfig.from_yaml(_CONFIG_PATH)
    df = report_app.fetch_dataframe(sql, config)
    if df is None:
        raise RuntimeError(
            "weekly_close query failed: Flight server unreachable and "
            "direct read-only DuckDB fallback failed."
        )
    return df


def compute_metric_frames(df_pivot: pd.DataFrame, tickers: Sequence[str],
                          benchmark: str, period: int,
                          min_valid: Optional[int] = None) -> dict:
    """Replicate every prompt-JSON metric as a per-week frame on the
    clean (all-tickers-valid) weekly index.

    Uses ``compute_rrg`` VERBATIM (rs/rs_ratio/rs_momentum/valid_mask)
    then derives velocity/heading/quadrant/deltas/lead_w/lag_w/
    consistency with the same formulas ``gen_ai_prompt`` applies to
    ``clean_ratio``/``clean_momo`` — vectorized over all weeks.

    ``min_valid`` (RRG-PORT-T6 calibration hook, default strict): when
    an int is given the date index is relaxed — a week is kept iff at
    least ``min_valid`` universe tickers have finite ratio AND momentum,
    instead of the verbatim all-tickers mask.  Late-IPO tickers then
    carry NaN metric rows on early dates; ``build_features`` drops them
    per date so they can never take a seat they did not exist for.
    Per-ticker metric VALUES are unchanged (same formulas, same lookback
    windows) — only the date index widens.
    """
    rrg = compute_rrg(df_pivot, tickers, benchmark, period)
    if min_valid is None:
        cr, cm = rrg["clean_ratio"], rrg["clean_momo"]
    else:
        ok = rrg["rs_ratio"].notna() & rrg["rs_momentum"].notna()
        mask = ok.sum(axis=1) >= int(min_valid)
        cr, cm = rrg["rs_ratio"][mask], rrg["rs_momentum"][mask]

    dr, dm = cr.diff(), cm.diff()
    velocity = np.sqrt(dr**2 + dm**2)
    velocity_prev = velocity.shift(1)
    # gen_ai_prompt: ACCELERATING iff velocity > prior velocity.
    vel_dir = pd.DataFrame(
        np.where(velocity > velocity_prev, "ACCELERATING", "DECELERATING"),
        index=cr.index, columns=cr.columns)

    # Heading: zero delta counts as positive (>= 0 -> NE over NW).
    heading = pd.DataFrame(
        np.select(
            [(dr >= 0) & (dm >= 0), (dr >= 0) & (dm < 0),
             (dr < 0) & (dm >= 0), (dr < 0) & (dm < 0)],
            _HEADINGS, default=None),
        index=cr.index, columns=cr.columns)

    quadrant = pd.DataFrame(
        np.select(
            [(cr >= 100) & (cm >= 100), (cr >= 100) & (cm < 100),
             (cr < 100) & (cm < 100), (cr < 100) & (cm >= 100)],
            _QUADRANTS, default=None),
        index=cr.index, columns=cr.columns)

    lead_w = ((cr >= 100) & (cm >= 100)).rolling(12, min_periods=1).sum()
    lag_w = ((cr < 100) & (cm < 100)).rolling(12, min_periods=1).sum()

    return {
        "ratio": cr, "momo": cm,
        "ratio_prev": cr.shift(1), "momo_prev": cm.shift(1),
        "dr": dr, "dm": dm,
        "velocity": velocity, "vel_dir": vel_dir,
        "heading": heading, "quadrant": quadrant,
        "quadrant_prev": quadrant.shift(1),
        "lead_w": lead_w, "lag_w": lag_w,
        "consistency": lead_w / 12 * 100,
        "lag_consistency": lag_w / 12 * 100,
        "angle": np.degrees(np.arctan2(dm, dr)),
        "dates": cr.index,
    }


def build_features(frames: dict, t) -> pd.DataFrame:
    """One week's per-ticker feature table for the rules engine.

    Columns: ratio, momo, ratio_prev, momo_prev, dr, dm, vel, heading,
    lead_w, lag_w, cons, lag_cons.  Rows = clean-series tickers with a
    finite ratio at ``t`` (the clean index guarantees this).
    """
    feat = pd.DataFrame({
        "ratio": frames["ratio"].loc[t],
        "momo": frames["momo"].loc[t],
        "ratio_prev": frames["ratio_prev"].loc[t],
        "momo_prev": frames["momo_prev"].loc[t],
        "dr": frames["dr"].loc[t],
        "dm": frames["dm"].loc[t],
        "vel": frames["velocity"].loc[t],
        "heading": frames["heading"].loc[t],
        "lead_w": frames["lead_w"].loc[t],
        "lag_w": frames["lag_w"].loc[t],
        "cons": frames["consistency"].loc[t],
        "lag_cons": frames["lag_consistency"].loc[t],
    })
    return feat.dropna(subset=["ratio", "momo"])


def lagging_share_series(frames: dict) -> pd.Series:
    """Share of the clean universe sitting in LAGGING per date —
    the breadth term of the bearish-regime flag (trainable option,
    default off per design Q3)."""
    q = frames["quadrant"]
    valid = q.notna().sum(axis=1).replace(0, np.nan)
    return (q == "LAGGING").sum(axis=1) / valid


def bearish_flags(spy_close: pd.Series, dates: Sequence, sma_w: int,
                  overrides: Optional[dict] = None,
                  lag_share: Optional[pd.Series] = None,
                  breadth_threshold: Optional[float] = None) -> pd.Series:
    """Bearish-regime flag per eval date: SPY close < SMA_w(SPY).

    Trainable breadth term (calibration hook): when ``lag_share`` and
    ``breadth_threshold`` are supplied the flag ALSO trips when the
    LAGGING-quadrant share of the universe is >= the threshold — OR
    semantics, either signal parks in SGOV.

    ``overrides`` maps ISO-date strings -> bool (the Net-call SGOV/cash
    override stanzas; empty by default, populated by T4's overlay).
    """
    sma = spy_close.rolling(sma_w, min_periods=sma_w).mean()
    flag = pd.Series(False, index=pd.DatetimeIndex(dates))
    mech = spy_close.reindex(flag.index) < sma.reindex(flag.index)
    flag = flag | mech.fillna(False)
    if lag_share is not None and breadth_threshold is not None:
        breadth = lag_share.reindex(flag.index) >= breadth_threshold
        flag = flag | breadth.fillna(False)
    if overrides:
        for d, v in overrides.items():
            flag[pd.Timestamp(d)] = bool(v)
    return flag


# ------------------------------------------------------------------
# Rules engine — weekly book selection
# ------------------------------------------------------------------


def new_book_state() -> dict:
    """State carried across rebalances: incumbent seats plus the
    consecutive-week counters (rank decay, squeeze)."""
    return {"longs": set(), "shorts": set(),
            "long_decay": {}, "short_decay": {}, "short_squeeze": {}}


def _score(feat_row, w_v: float, w_c: float, side: str) -> float:
    """rank score = w_v·velocity_1w + w_c·consistency.

    Longs score on lead-consistency; shorts on the lag-consistency
    mirror (design: shorts rank by velocity desc, tiebreak lag_w).
    """
    vel = feat_row["vel"]
    if not np.isfinite(vel):
        return -np.inf
    cons_col = "cons" if side == "long" else "lag_cons"
    return w_v * vel + w_c * feat_row[cons_col]


def compute_score_frames(frames: dict, w_v: float,
                         w_c: float) -> Dict[str, pd.DataFrame]:
    """Vectorized rank-score frames — the frame-level twin of
    ``_score`` (longs on consistency, shorts on the lag-consistency
    mirror).  Non-finite velocity maps to -inf, matching ``_score``
    exactly.  Calibration hook: a parameter sweep computes scores once
    per combo instead of per-week ``DataFrame.apply``."""
    vel = frames["velocity"]
    long_s = w_v * vel + w_c * frames["consistency"]
    short_s = w_v * vel + w_c * frames["lag_consistency"]
    finite = np.isfinite(vel)
    return {"long": long_s.where(finite, -np.inf),
            "short": short_s.where(finite, -np.inf)}


def _fill_seats(cands: list, k: int, delta: float, fam_of: dict,
                used_fam: set, blocked_fam: set, picked: set) -> list:
    """Greedy seat fill by (score + δ·incumbent) descending.

    A challenger displaces an incumbent only when its raw score beats
    the incumbent's by > δ — the hysteresis rule — which the +δ
    incumbent bonus implements exactly.  Skips tickers whose family is
    already used on this side or blocked by the other book.
    """
    # adj-score desc, ticker asc on exact ties (deterministic).
    order = sorted(
        cands,
        key=lambda c: (-(c["score"] + (delta if c["incumbent"] else 0.0)),
                       c["ticker"]))
    out = []
    for c in order:  # justified: sequential seat assignment with family constraints — ranking is inherently ordered, seats ≤10.
        t = c["ticker"]
        if len(out) >= k or t in picked:
            continue
        fam = fam_of.get(t)
        if fam and (fam in used_fam or fam in blocked_fam):
            continue
        out.append(t)
        picked.add(t)
        if fam:
            used_fam.add(fam)
    return out


def select_book(feat: pd.DataFrame, state: dict, params: dict,
                fam_of: dict) -> tuple:
    """One rebalance: exits -> new qualifiers -> hysteresis seat fill
    -> family dedup (same-side, then no-family-both-sides) -> refill.

    Returns ``(new_state, record)`` where record carries the picked
    longs/shorts (with score + reason), fired exits, and flags.
    """
    ent, ext = params["entries"], params["exits"]
    rk = params["rank"]
    seats_l, seats_s = params["long_seats"], params["short_seats"]
    band_l = seats_l + ext["long_rank_band"]
    band_s = seats_s + ext["short_rank_band"]
    n_decay, m_squeeze = ext["rank_decay_weeks_n"], ext["squeeze_weeks_m"]
    depth = ent.get("min_cross_depth", 0.0)
    allow_l = set(ent["long_heading_allow"])
    allow_s = set(ent["short_heading_allow"])

    feat = feat.loc[[t for t in feat.index if t not in NO_SEAT]]
    rec = {"longs": [], "shorts": [], "exits": [], "flags": []}

    if {"score_l", "score_s"} <= set(feat.columns):
        # Calibration fast path: scores precomputed on the full metric
        # frames via compute_score_frames (identical to _score).
        score_l, score_s = feat["score_l"], feat["score_s"]
    else:
        score_l = feat.apply(lambda r: _score(r, rk["w_velocity"],
                                              rk["w_consistency"], "long"),
                             axis=1)
        score_s = feat.apply(lambda r: _score(r, rk["w_velocity"],
                                              rk["w_consistency"], "short"),
                             axis=1)

    # Rank within each side's eligible pool (ratio>=100 longs /
    # ratio<100 shorts) for the rank-decay test.
    pool_l = score_l[feat["ratio"] >= 100].sort_values(ascending=False)
    pool_s = score_s[feat["ratio"] < 100].sort_values(ascending=False)
    rank_l = {t: i + 1 for i, t in enumerate(pool_l.index)}
    rank_s = {t: i + 1 for i, t in enumerate(pool_s.index)}

    # ---- exits (before entries; a flipped name may re-enter) ----
    keep_l, decay_l = set(), {}
    for t in sorted(state["longs"]):  # justified: incumbents ≤10; per-name exit tests are stateful counters, not a frame op.
        if t not in feat.index:
            rec["exits"].append({"ticker": t, "side": "long",
                                 "reason": "missing_metrics"})
            rec["flags"].append(f"incumbent_missing:{t}")
            continue
        f = feat.loc[t]
        if f["ratio"] < 100:
            rec["exits"].append({"ticker": t, "side": "long",
                                 "reason": "ratio_below_100"})
            continue
        if f["heading"] == "SW":
            rec["exits"].append({"ticker": t, "side": "long",
                                 "reason": "heading_sw"})
            continue
        decay = (state["long_decay"].get(t, 0) + 1
                 if rank_l.get(t, len(pool_l) + 1) > band_l else 0)
        if decay >= n_decay:
            rec["exits"].append({"ticker": t, "side": "long",
                                 "reason": "rank_decay"})
            continue
        keep_l.add(t)
        decay_l[t] = decay

    keep_s, decay_s, squeeze_s = set(), {}, {}
    for t in sorted(state["shorts"]):  # justified: incumbents ≤5; stateful counters per name.
        if t not in feat.index:
            rec["exits"].append({"ticker": t, "side": "short",
                                 "reason": "missing_metrics"})
            rec["flags"].append(f"incumbent_missing:{t}")
            continue
        f = feat.loc[t]
        if f["ratio"] >= 100:
            rec["exits"].append({"ticker": t, "side": "short",
                                 "reason": "ratio_recovered_100"})
            continue
        squeeze = (state["short_squeeze"].get(t, 0) + 1
                   if f["heading"] == "NE" else 0)
        if squeeze >= m_squeeze:
            rec["exits"].append({"ticker": t, "side": "short",
                                 "reason": "squeeze_heading_ne"})
            continue
        decay = (state["short_decay"].get(t, 0) + 1
                 if rank_s.get(t, len(pool_s) + 1) > band_s else 0)
        if decay >= n_decay:
            rec["exits"].append({"ticker": t, "side": "short",
                                 "reason": "rank_decay"})
            continue
        keep_s.add(t)
        decay_s[t] = decay
        squeeze_s[t] = squeeze

    # ---- new qualifiers ----
    heading_ok_l = feat["heading"].isin(allow_l) if allow_l else True
    cross_l = ((feat["ratio_prev"] < 100) & (feat["ratio"] >= 100)
               & ((feat["ratio"] - 100) >= depth) & heading_ok_l)
    reason_l = pd.Series(np.where(cross_l, "cross", ""), index=feat.index)
    if ent.get("long_momentum_cross_ge100"):
        alt_l = ((feat["momo_prev"] < 100) & (feat["momo"] >= 100)
                 & (feat["ratio"] >= 100)
                 & ((feat["momo"] - 100) >= depth) & heading_ok_l)
        reason_l = np.where(cross_l, "cross",
                            np.where(alt_l, "momentum_cross", ""))
        reason_l = pd.Series(reason_l, index=feat.index)
    qual_l = set(reason_l[reason_l != ""].index) - keep_l

    heading_ok_s = feat["heading"].isin(allow_s) if allow_s else True
    cross_s = ((feat["ratio_prev"] >= 100) & (feat["ratio"] < 100)
               & ((100 - feat["ratio"]) >= depth) & heading_ok_s)
    reason_s = pd.Series(np.where(cross_s, "cross", ""), index=feat.index)
    if ent.get("short_momentum_cross_lt100"):
        alt_s = ((feat["momo_prev"] >= 100) & (feat["momo"] < 100)
                 & (feat["ratio"] < 100)
                 & ((100 - feat["momo"]) >= depth) & heading_ok_s)
        reason_s = np.where(cross_s, "cross",
                            np.where(alt_s, "momentum_cross", ""))
        reason_s = pd.Series(reason_s, index=feat.index)
    qual_s = set(reason_s[reason_s != ""].index) - keep_s

    # ---- seat fill (hysteresis δ via incumbent score bonus) ----
    cands_l = ([{"ticker": t, "score": score_l[t], "incumbent": True,
                 "reason": "incumbent"} for t in keep_l]
               + [{"ticker": t, "score": score_l[t], "incumbent": False,
                   "reason": reason_l[t]} for t in qual_l])
    cands_s = ([{"ticker": t, "score": score_s[t], "incumbent": True,
                 "reason": "incumbent",
                 "lag_w": feat.loc[t, "lag_w"]} for t in keep_s]
               + [{"ticker": t, "score": score_s[t], "incumbent": False,
                   "reason": reason_s[t],
                   "lag_w": feat.loc[t, "lag_w"]} for t in qual_s])
    # Shorts: velocity-desc then lag_w desc on exact-score ties —
    # resolved inside _fill_seats' adj-score ordering; lag_w folded in
    # only as an epsilon tiebreak to keep the sort total & deterministic.
    for c in cands_s:  # justified: ≤few-dozen dicts; adds a 1e-9 lag_w epsilon tiebreak to each score.
        c["score"] += 1e-9 * float(c["lag_w"])

    used_l, used_s = set(), set()
    pick_l = _fill_seats(cands_l, seats_l, rk["hysteresis_delta"],
                         fam_of, used_l, set(), set())
    pick_s = _fill_seats(cands_s, seats_s, rk["hysteresis_delta"],
                         fam_of, used_s, set(), set())

    # ---- no family on both sides: the lower-ranked side yields ----
    fam_l = {fam_of[t]: t for t in pick_l if t in fam_of}
    fam_s = {fam_of[t]: t for t in pick_s if t in fam_of}
    conflicts = sorted(set(fam_l) & set(fam_s))
    drop_l, drop_s = set(), set()
    for fam in conflicts:  # justified: conflicts are rare (a family on both books); per-family rank comparison is a tiny ordered resolution.
        lm, sm = fam_l[fam], fam_s[fam]
        frac_l = pick_l.index(lm) / max(seats_l, 1)
        frac_s = pick_s.index(sm) / max(seats_s, 1)
        if frac_s <= frac_l:        # tie -> short yields (conservative)
            drop_s.add(sm)
        else:
            drop_l.add(lm)
    for t in drop_l:  # justified: ≤1 ticker per conflicted family.
        used_l.discard(fam_of[t]); pick_l.remove(t)
        rec["flags"].append(f"family_conflict_dropped_long:{t}")
    for t in drop_s:
        used_s.discard(fam_of[t]); pick_s.remove(t)
        rec["flags"].append(f"family_conflict_dropped_short:{t}")

    # Refill vacated seats (shorts first — scarcer book claims families
    # first); the other side's current book blocks its families.
    picked_s, picked_l = set(pick_s), set(pick_l)
    fams_other_s = {fam_of[t] for t in pick_s if t in fam_of}
    fams_other_l = {fam_of[t] for t in pick_l if t in fam_of}
    if len(pick_s) < seats_s:
        add = _fill_seats(cands_s, seats_s - len(pick_s),
                          rk["hysteresis_delta"], fam_of, used_s,
                          fams_other_l, picked_s)
        pick_s += add
    if len(pick_l) < seats_l:
        add = _fill_seats(cands_l, seats_l - len(pick_l),
                          rk["hysteresis_delta"], fam_of, used_l,
                          fams_other_s | {fam_of[t] for t in pick_s
                                          if t in fam_of},
                          picked_l)
        pick_l += add

    rec["longs"] = [{"ticker": t, "score": round(score_l[t], 4),
                     "reason": ("incumbent" if t in keep_l
                                else reason_l[t])}
                    for t in pick_l]
    rec["shorts"] = [{"ticker": t,
                      "score": round(score_s[t] - 1e-9 * float(feat.loc[t, "lag_w"]), 4),
                      "reason": ("incumbent" if t in keep_s
                                 else reason_s[t])}
                     for t in pick_s]

    new_state = {"longs": set(pick_l), "shorts": set(pick_s),
                 "long_decay": decay_l, "short_decay": decay_s,
                 "short_squeeze": squeeze_s}
    return new_state, rec


def target_weights(longs: Sequence[str], shorts: Sequence[str],
                   park_ticker: str, params: dict) -> Dict[str, float]:
    """Signed NAV weights for the week.

    Proceeds-funded: each filled long seat = long_seat_base +
    long_seat_per_short·(#filled shorts); unfilled long seats park the
    same per-seat weight in the park ticker.  Total long-side weight =
    1 + short_gross; shorts sum to −short_gross; net invested = 1.
    """
    n_l, n_s = len(longs), len(shorts)
    w_seat = params["long_seat_base"] + params["long_seat_per_short"] * n_s
    w = {t: w_seat for t in longs}
    if n_l < params["long_seats"]:
        w[park_ticker] = w.get(park_ticker, 0.0) + (params["long_seats"] - n_l) * w_seat
    for t in shorts:  # justified: ≤5 entries; dict update per short seat.
        w[t] = -params["short_seat_pct"]
    return w


# ------------------------------------------------------------------
# Cost model — IBKR Pro Fixed
# ------------------------------------------------------------------


def commission_ibkr_fixed(trade_value: float, price: float,
                          costs: dict) -> float:
    """$0.005/share, min $1.00/order, max 1% of trade value."""
    tv = abs(trade_value)
    if tv <= 0 or price <= 0 or not np.isfinite(price):
        return 0.0
    shares = tv / price
    return float(min(max(shares * costs["commission_per_share"],
                         costs["min_commission"]),
                     costs["max_pct_of_trade"] * tv))


def slippage_cost(trade_value: float, costs: dict) -> float:
    """Parameterized half-spread, bps of trade value, per side."""
    return abs(trade_value) * costs["slippage_bps"] / 1e4


def borrow_cost(short_notional: float, days: int, costs: dict) -> float:
    """Annualized bps on short notional, accrued over ``days``."""
    return short_notional * costs["short_borrow_bps_annual"] / 1e4 * days / 365.0


# ------------------------------------------------------------------
# Backtest engine
# ------------------------------------------------------------------


def run_backtest(df_pivot: pd.DataFrame, frames: dict,
                 eval_dates: Sequence, rules: dict,
                 nav_start: float = 100_000.0,
                 raw_pivot: Optional[pd.DataFrame] = None,
                 feat_map: Optional[dict] = None,
                 score_frames: Optional[dict] = None) -> dict:
    """Walk-forward weekly rebalance over ``eval_dates``.

    Signal Friday-close execution: weights chosen at t earn the
    t→t+1 interval; costs (commission + slippage) are charged on the
    rebalance trade notional, borrow accrues per interval on short
    notional.  Missing bars carry flat (ffill'd price, 0 interval
    return) and are flagged.  Bearish weeks park the residual in SGOV;
    when SGOV has no quote at t (pre its 2020-06-05 first price) the
    residual parks in SPY instead — flagged ``park_fallback:SGOV->SPY``.

    Calibration hooks (pure caches — results identical to the default
    path): ``feat_map`` maps eval-date Timestamp -> prebuilt feature
    frame (skips ``build_features``); ``score_frames`` supplies the
    ``compute_score_frames`` output (skips per-week ``DataFrame.apply``
    scoring).  The trainable breadth term engages when
    ``params.breadth_enabled`` is true: the LAGGING-quadrant share of
    the universe >= ``params.breadth_lagging_threshold`` also trips
    the bearish flag (OR with the SMA term).
    """
    params, costs = rules["params"], rules["costs"]
    fam_of = family_map(rules)
    overrides = rules.get("regime_overrides") or {}
    lag_share = (lagging_share_series(frames)
                 if params.get("breadth_enabled") else None)
    flags_b = bearish_flags(df_pivot[BENCHMARK], eval_dates,
                            params["bearish_sma_weeks"], overrides,
                            lag_share=lag_share,
                            breadth_threshold=params.get(
                                "breadth_lagging_threshold", 0.55))

    # Raw (un-ffilled) presence mask for carry-flat flags; when not
    # supplied every held bar is treated as present.
    raw_pivot = raw_pivot.notna() if raw_pivot is not None else None

    state = new_book_state()
    nav_net, nav_gross, nav_spy = nav_start, nav_start, nav_start
    weights: Dict[str, float] = {}
    weeks, flags_all = [], []

    for i, t in enumerate(eval_dates):  # justified: the rebalance is a sequential state machine — incumbents, decay counters and NAV path are inherently order-dependent.
        t = pd.Timestamp(t)
        bearish = bool(flags_b.loc[t]) if t in flags_b.index else False
        park = "SGOV" if bearish else "SPY"
        # Pre-IPO park fallback (RRG-PORT-T6): SGOV only prices from
        # 2020-06-05 — on a bearish week with no SGOV quote the residual
        # cannot actually be parked, and the interval math would
        # silently flat-line it at 0 via carry_flat.  Fall back to SPY
        # for that week (documented rule) and flag it.
        park_fallback = False
        if park == "SGOV" and (
                "SGOV" not in df_pivot.columns
                or t not in df_pivot.index
                or not np.isfinite(df_pivot.loc[t, "SGOV"])):
            park, park_fallback = "SPY", True
        feat = (feat_map[t] if feat_map is not None
                else build_features(frames, t))
        if score_frames is not None:
            feat = feat.copy()
            feat["score_l"] = (score_frames["long"].loc[t]
                               .reindex(feat.index))
            feat["score_s"] = (score_frames["short"].loc[t]
                               .reindex(feat.index))
        state, rec = select_book(feat, state, params, fam_of)
        w_tgt = target_weights([x["ticker"] for x in rec["longs"]],
                               [x["ticker"] for x in rec["shorts"]],
                               park, params)

        # --- rebalance trades vs drifted weights; charge costs ---
        tickers_all = sorted(set(weights) | set(w_tgt))
        prices = df_pivot.loc[t]
        commission = slippage = 0.0
        turnover = 0.0
        for tk in tickers_all:  # justified: ≤16 positions; each trade leg prices commission/slippage individually.
            tv = (w_tgt.get(tk, 0.0) - weights.get(tk, 0.0)) * nav_net
            if tv == 0:
                continue
            turnover += abs(tv)
            commission += commission_ibkr_fixed(tv, prices.get(tk, np.nan),
                                                costs)
            slippage += slippage_cost(tv, costs)
        nav_net -= commission + slippage
        nav_gross = nav_gross  # gross path ignores costs
        weights = dict(w_tgt)

        wk = {"date": t.date().isoformat(), "bearish": bearish,
              "park": park if any(k == park for k in weights) else None,
              "park_weight": round(weights.get(park, 0.0), 4),
              "longs": rec["longs"], "shorts": rec["shorts"],
              "exits": rec["exits"], "flags": list(rec["flags"]),
              "weights": {k: round(v, 6) for k, v in weights.items()},
              "costs": {"commission": round(commission, 2),
                        "slippage": round(slippage, 2), "borrow": 0.0},
              "turnover": round(turnover / nav_net, 6),
              "nav_net": None, "nav_gross": None, "nav_spy": None,
              "ret_net": None, "ret_gross": None, "ret_spy": None}
        if park_fallback:
            wk["flags"].append("park_fallback:SGOV->SPY")

        # NAV snapshot at the rebalance date (post-cost for net).
        wk["nav_gross"], wk["nav_net"], wk["nav_spy"] = (
            round(nav_gross, 2), round(nav_net, 2), round(nav_spy, 2))

        # --- interval return t -> t+1 ---
        if i + 1 < len(eval_dates):
            t2 = pd.Timestamp(eval_dates[i + 1])
            p0 = df_pivot.loc[t]
            p1 = df_pivot.loc[t2] if t2 in df_pivot.index else None
            rets = {}
            for tk, w in weights.items():  # justified: ≤16 positions; per-position interval return + carry-flat flag.
                if p1 is None or not np.isfinite(p0.get(tk, np.nan)) \
                        or not np.isfinite(p1.get(tk, np.nan)):
                    rets[tk] = 0.0
                    wk["flags"].append(f"carry_flat:{tk}")
                    continue
                if (raw_pivot is not None and tk in raw_pivot.columns
                        and t2 in raw_pivot.index
                        and not raw_pivot.loc[t2, tk]):
                    wk["flags"].append(f"carry_flat:{tk}")
                rets[tk] = p1[tk] / p0[tk] - 1.0
            r_p = sum(w * rets[tk] for tk, w in weights.items())
            days = (t2 - t).days
            short_not = sum(-w for w in weights.values() if w < 0) * nav_net
            borrow = borrow_cost(short_not, days, costs)
            r_net = r_p - (commission + slippage + borrow) / nav_net
            nav_gross *= 1 + r_p
            nav_net *= 1 + r_net
            r_spy = (p1[BENCHMARK] / p0[BENCHMARK] - 1.0
                     if p1 is not None else 0.0)
            nav_spy *= 1 + r_spy
            # weights drift into the next rebalance
            denom = 1 + r_p
            weights = {tk: w * (1 + rets[tk]) / denom
                       for tk, w in weights.items()}
            wk["costs"]["borrow"] = round(borrow, 2)
            wk["ret_gross"], wk["ret_net"], wk["ret_spy"] = (
                round(r_p, 6), round(r_net, 6), round(r_spy, 6))
        weeks.append(wk)
        flags_all.extend(wk["flags"])

    rets_net = [w["ret_net"] for w in weeks if w["ret_net"] is not None]
    rets_gross = [w["ret_gross"] for w in weeks if w["ret_gross"] is not None]
    rets_spy = [w["ret_spy"] for w in weeks if w["ret_spy"] is not None]
    return {
        "weeks": weeks,
        "stats": {
            "rra_130_30_net": _series_stats(rets_net,
                                            [w["nav_net"] for w in weeks],
                                            rets_spy, weeks),
            "rra_130_30_gross": _series_stats(rets_gross,
                                              [w["nav_gross"] for w in weeks],
                                              rets_spy, None),
            "spy_100": _series_stats(rets_spy,
                                     [w["nav_spy"] for w in weeks],
                                     rets_spy, None),
        },
        "flags": sorted(set(flags_all)),
    }


def _series_stats(rets: list, nav_path: list, rets_spy: list,
                  weeks: Optional[list]) -> dict:
    """Standard weekly-series stats; Sharpe/vol annualize with √52.
    Book-level fields (turnover/seats/cost drag) are only emitted when
    ``weeks`` is given — i.e. for the rule book, not the SPY baseline."""
    r = pd.Series(rets, dtype=float)
    n = len(r)
    nav = pd.Series(nav_path, dtype=float)
    cum = nav.iloc[-1] / nav.iloc[0] - 1 if len(nav) > 1 else 0.0
    ann = (1 + cum) ** (52.0 / n) - 1 if n else 0.0
    vol = r.std(ddof=1) * np.sqrt(52) if n > 1 else 0.0
    sharpe = (r.mean() / r.std(ddof=1) * np.sqrt(52)
              if n > 1 and r.std(ddof=1) > 0 else 0.0)
    peak = nav.cummax()
    maxdd = float(((nav - peak) / peak).min()) if len(nav) else 0.0
    spy = pd.Series(rets_spy, dtype=float)
    hit = float((r > spy.reindex(r.index)).mean()) if n else 0.0
    out = {
        "n_intervals": n,
        "cum_return": round(cum, 4),
        "ann_return": round(ann, 4),
        "ann_vol": round(float(vol), 4),
        "sharpe": round(float(sharpe), 3),
        "max_drawdown": round(maxdd, 4),
        "hit_rate_vs_spy": round(hit, 3),
        "best_week": round(float(r.max()), 4) if n else 0.0,
        "worst_week": round(float(r.min()), 4) if n else 0.0,
    }
    if weeks is not None:
        tos = [w["turnover"] for w in weeks]
        seats = [len(w["longs"]) for w in weeks]
        sseats = [len(w["shorts"]) for w in weeks]
        costs = [w["costs"] for w in weeks]
        out.update({
            "avg_turnover_per_rebal": (round(float(np.mean(tos)), 4)
                                      if tos else 0.0),
            "avg_long_seats": (round(float(np.mean(seats)), 2)
                               if seats else 0.0),
            "avg_short_seats": (round(float(np.mean(sseats)), 2)
                                if sseats else 0.0),
            "cost_drag_total": round(sum(c["commission"] + c["slippage"]
                                         + c["borrow"] for c in costs), 2),
        })
    return out


# ------------------------------------------------------------------
# --check-metrics: replication self-check vs the prompt JSONs
# ------------------------------------------------------------------


def report_dates(rra_dir: os.PathLike | str = DOCS_RRA) -> list:
    """The dated report Fridays parsed from docs/rra filenames."""
    out = []
    for f in sorted(Path(rra_dir).glob("*_analysis_prompt.json")):
        m = _REPORT_RE.search(f.name)
        if m:
            out.append(date.fromisoformat(m.group(1)))
    return out


def _cmp(got, exp, tol, path, mismatches, counts, field):
    counts[field] = counts.get(field, 0) + 1
    if isinstance(exp, str):
        ok = got == exp
    else:
        ok = (got is not None and np.isfinite(got)
              and abs(float(got) - float(exp)) <= tol)
    if not ok and len(mismatches) < 200:
        mismatches.append(f"{path}: got {got!r} expected {exp!r}")
    return ok


def check_metrics(frames: dict, prompt_dir: os.PathLike | str,
                  since: Optional[date] = None) -> dict:
    """Diff recomputed metrics against every dated prompt JSON.

    Compares all 15 per-ticker JSON fields; the AC-required four
    (rs_ratio, rs_momentum, velocity_1w, heading) are a subset.
    """
    idx = frames["dates"]
    mismatches, counts, bad = [], {}, 0
    n_files = 0
    for f in sorted(Path(prompt_dir).glob("*_analysis_prompt.json")):
        payload = json.loads(f.read_text(encoding="utf-8"))
        snap = payload["market_snapshot"]
        ad = pd.Timestamp(snap["analysis_date"])
        if since is not None and ad.date() < since:
            continue
        n_files += 1
        if ad not in idx:
            mismatches.append(f"{f.name}: analysis_date {ad.date()} "
                              "absent from recomputed clean index")
            continue
        pos = idx.get_loc(ad)
        # Row views once per file — Series.iloc[pos] is the expensive
        # op; .get(ticker) on the view is cheap.
        cur = {c: frames[c].iloc[pos] for c in
               ("ratio", "momo", "quadrant", "angle", "velocity",
                "vel_dir", "dr", "dm", "heading", "lead_w", "lag_w",
                "consistency")}
        prv = ({c: frames[c].iloc[pos - 1] for c in
                ("ratio", "momo", "quadrant")} if pos >= 1 else {})
        td = snap["ticker_data"]
        for tk in sorted(td):  # justified: 99-ticker dict traversal for per-field diff reporting — not a frame op.
            d = td[tk]
            cp, tr, ps = d["current_position"], d["trajectory"], d["persistence"]
            qp = prv.get("quadrant", pd.Series(dtype=object)).get(tk)
            if qp is not None and not isinstance(qp, str):
                qp = None  # NaN / absent guard
            checks = [
                ("rs_ratio", cur["ratio"].get(tk), cp["rs_ratio"], _TOL2),
                ("rs_momentum", cur["momo"].get(tk), cp["rs_momentum"], _TOL2),
                ("quadrant", cur["quadrant"].get(tk), cp["quadrant"], 0),
                ("angle_deg", cur["angle"].get(tk), cp["angle_deg"], _TOL1),
                ("velocity_1w", cur["velocity"].get(tk),
                 tr["velocity_1w"], _TOL2),
                ("velocity_direction", cur["vel_dir"].get(tk),
                 tr["velocity_direction"], 0),
                ("prev_rs_ratio",
                 prv.get("ratio", pd.Series(dtype=float)).get(tk),
                 tr["prev_rs_ratio"], _TOL2),
                ("prev_rs_momentum",
                 prv.get("momo", pd.Series(dtype=float)).get(tk),
                 tr["prev_rs_momentum"], _TOL2),
                ("delta_rs_ratio", cur["dr"].get(tk),
                 tr["delta_rs_ratio"], _TOL2),
                ("delta_rs_momentum", cur["dm"].get(tk),
                 tr["delta_rs_momentum"], _TOL2),
                ("heading", cur["heading"].get(tk), tr["heading"], 0),
                ("prev_quadrant", qp, tr["prev_quadrant"], 0),
                ("quadrant_change",
                 ("UNCHANGED" if qp == cp["quadrant"]
                  else f"{qp}->{cp['quadrant']}"),
                 tr["quadrant_change"], 0),
                ("lead_weeks_3m", cur["lead_w"].get(tk),
                 ps["lead_weeks_3m"], 0.5),
                ("lag_weeks_3m", cur["lag_w"].get(tk),
                 ps["lag_weeks_3m"], 0.5),
                ("consistency_score", cur["consistency"].get(tk),
                 ps["consistency_score"], _TOL1),
            ]
            for field, got, exp, tol in checks:  # justified: 16-field per-ticker comparison list — flat field iteration, not a transform.
                if not _cmp(got, exp, tol, f"{f.name}:{tk}.{field}",
                            mismatches, counts, field):
                    bad += 1
    return {"ok": bad == 0 and not mismatches, "files": n_files,
            "fields_compared": counts, "n_mismatch": bad,
            "mismatches": mismatches}


# ------------------------------------------------------------------
# Output artifacts
# ------------------------------------------------------------------


def emit_json(result: dict, rules: dict, eval_dates: Sequence,
              path: os.PathLike | str, universe: Sequence[str]) -> None:
    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "rules_version": rules.get("version"),
        "calibrated_through": rules.get("calibrated_through"),
        "nav_start": 100000.0,
        "universe_size": len(universe),
        "eval_window": {"first": str(pd.Timestamp(eval_dates[0]).date()),
                        "last": str(pd.Timestamp(eval_dates[-1]).date()),
                        "n_weeks": len(eval_dates)},
        "execution": "signal-Friday-close (same bar as signal; "
                     "lookahead-free, mildly optimistic vs next-session)",
        "stats": result["stats"],
        "weeks": result["weeks"],
        "flags": result["flags"],
    }
    Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _stat_row(name: str, s: dict) -> str:
    to = (f"{s['avg_turnover_per_rebal']:.1%}"
          if "avg_turnover_per_rebal" in s else "—")
    cd = (f"${s['cost_drag_total']:,.0f}"
          if "cost_drag_total" in s else "—")
    return (f"| {name} | {s['cum_return']:.1%} | {s['ann_return']:.1%} "
            f"| {s['ann_vol']:.1%} | {s['sharpe']:.2f} "
            f"| {s['max_drawdown']:.1%} | {s['hit_rate_vs_spy']:.0%} "
            f"| {to} | {cd} |")


def emit_md(result: dict, rules: dict, eval_dates: Sequence,
            path: os.PathLike | str, universe: Sequence[str]) -> None:
    p = rules["params"]
    st = result["stats"]
    wk = result["weeks"]
    lines = [
        "# RRA Portfolio Backtest — 130/30 RRG rules book",
        "",
        f"Generated: {datetime.now().isoformat(timespec='seconds')} · "
        f"rules version `{rules.get('version')}` · "
        f"calibrated_through: {rules.get('calibrated_through')}",
        "",
        "## Methodology",
        "",
        "- Weekly Friday-close rebalance over the dated RRA report "
        "weeks; signal = same-bar close (lookahead-free, mildly "
        "optimistic vs Monday execution).",
        f"- {p['long_seats']} long seats × "
        f"{p['long_seat_base']:.0%} base + "
        f"{p['long_seat_per_short']:.1%}×#shorts each "
        f"(proceeds-funded: long gross = 100% + short gross); "
        f"{p['short_seats']} short seats × {p['short_seat_pct']:.0%}.",
        "- Long entry: `rs_ratio` cross ≥100"
        + (" (+momentum-cross alt)" if p["entries"].get(
            "long_momentum_cross_ge100") else "")
        + "; exits: ratio <100 / heading ↙ / rank decay "
        f"{p['exits']['rank_decay_weeks_n']}w. Shorts mirror.",
        "- Rank score = "
        f"{p['rank']['w_velocity']}·velocity + "
        f"{p['rank']['w_consistency']}·consistency; incumbent "
        f"hysteresis δ = {p['rank']['hysteresis_delta']}; "
        "one name per ETF family per book, family never both sides.",
        f"- Unfilled long seats park in SPY (SGOV when bearish: SPY < "
        f"{p['bearish_sma_weeks']}w SMA; SGOV pre-IPO weeks fall back "
        "to SPY).",
        "- Costs (IBKR Pro Fixed): "
        f"${rules['costs']['commission_per_share']}/sh min "
        f"${rules['costs']['min_commission']} cap "
        f"{rules['costs']['max_pct_of_trade']:.0%} of trade + "
        f"{rules['costs']['slippage_bps']} bps slippage + "
        f"{rules['costs']['short_borrow_bps_annual']} bps/yr short "
        "borrow. Headline = net-of-cost.",
        "- Universe: "
        f"{len(universe)} ETFs (the dashboard preset); Close = "
        "adjusted total-return from `weekly_close`.",
        "",
        "## Headline stats (net of costs)",
        "",
        "| Series | Cum | Ann | Vol | Sharpe | MaxDD | Hit vs SPY | "
        "Turnover/rebal | Cost drag |",
        "|---|---|---|---|---|---|---|---|---|",
        _stat_row("RRA-130/30 (net)", st["rra_130_30_net"]),
        _stat_row("RRA-130/30 (gross)", st["rra_130_30_gross"]),
        _stat_row("SPY 100%", st["spy_100"]),
        "",
        f"~{st['rra_130_30_net']['n_intervals']} weekly intervals — "
        "illustrative; parameters per the rules file version above "
        "(seed until T2 calibration, calibrated thereafter).",
        "",
        "## Weekly book",
        "",
        "| Date | Longs | Shorts | Park | Ret (net) | SPY | NAV net |",
        "|---|---|---|---|---|---|---|",
    ]
    for w in wk:  # justified: per-week markdown row assembly — string formatting per record, not a transform.
        longs = ",".join(x["ticker"] for x in w["longs"]) or "—"
        shorts = ",".join(x["ticker"] for x in w["shorts"]) or "—"
        park = (f"{w['park']} {w['park_weight']:.0%}" if w["park"]
                else "—")
        lines.append(
            f"| {w['date']} | {longs} | {shorts} | {park} "
            f"| {'' if w['ret_net'] is None else format(w['ret_net'], '.2%')} "
            f"| {'' if w['ret_spy'] is None else format(w['ret_spy'], '.2%')} "
            f"| {w['nav_net']:,.0f} |")
    lines += [
        "",
        "## Caveats",
        "",
        "- Backtest over adjusted closes; no dividends/corporate-action "
        "friction beyond the adjustment already in `weekly_close`.",
        "- Parameters come from the rules file shown above — seed "
        "defaults were refit by the RRG-PORT-T2 calibration on the "
        "Jan-2026+ computed series (see portfolio_calibration.md).",
        "- Short-borrow 50 bps assumes general-collateral liquidity; "
        "HTB risk disclosed, not modeled.",
        "- Flags: " + (", ".join(result["flags"]) or "none"),
        "",
    ]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


# ------------------------------------------------------------------
# CLI
# ------------------------------------------------------------------


def _load_prices(eval_start: date, config=None, fetch_fn=None):
    """Fetch closes for universe + benchmark + park from a warm-up
    start and return (long_df, pivot)."""
    tickers = build_universe()
    all_t = sorted(set(tickers) | {BENCHMARK, "SGOV"})
    start = (eval_start - timedelta(days=_WARMUP_DAYS)).isoformat()
    df = fetch_closes(all_t, start, config=config, fetch_fn=fetch_fn)
    if df is None or df.empty:
        raise ValueError(f"No weekly_close rows returned from {start}.")
    raw = df.copy()
    raw["Date"] = pd.to_datetime(raw["Date"])
    raw_pivot = raw.pivot(index="Date", columns="Ticker", values="Close")
    return df, pivot_closes(df), raw_pivot


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(
        description="RRA-PORT 130/30 rules-portfolio engine — "
                    "metric replication check + weekly backtest.")
    parser.add_argument("--check-metrics", action="store_true",
                        help="diff recomputed RRG metrics vs the dated "
                             "analysis_prompt.json files; exit 0 on match")
    parser.add_argument("--rebuild", action="store_true",
                        help="run the full backtest and write "
                             "docs/rra/portfolio_backtest.json + portfolio.md")
    parser.add_argument("--since", default=None,
                        help="evaluation window start YYYY-MM-DD "
                             "(default: the dated report Fridays; with "
                             "--since every clean weekly date >= since "
                             "is evaluated — for the T2 calibrator)")
    parser.add_argument("--rules", default=str(DEFAULT_RULES_PATH),
                        help="rules YAML path")
    parser.add_argument("--min-valid", type=float, default=None,
                        help="relaxed clean index (RRG-PORT-T6/T7): keep "
                             "a week when at least this many universe "
                             "tickers have valid metrics — <=1 = fraction "
                             "of the universe (0.5 matches the T6 "
                             "calibrator), >1 = absolute count. "
                             "Default: strict all-tickers mask")
    parser.add_argument("--out-stem", default=None,
                        help="write <stem>.json + <stem>.md instead of "
                             "the publish artifacts "
                             "(portfolio_backtest.json / portfolio.md); "
                             "a bare stem resolves under docs/rra")
    parser.add_argument("--dry-run", action="store_true",
                        help="compute + print summary; write nothing")
    args = parser.parse_args(argv)
    if not (args.check_metrics or args.rebuild):
        parser.error("one of --check-metrics / --rebuild is required")

    since = date.fromisoformat(args.since) if args.since else None
    rdates = report_dates()
    eval_start = since or min(rdates)
    df, pivot, raw_pivot = _load_prices(eval_start, fetch_fn=None)

    universe = build_universe()
    # --min-valid (RRG-PORT-T7): relax the clean index like the T6
    # calibrator (a fraction resolves to ceil(frac * universe));
    # default None = the strict all-tickers mask the publish path uses.
    min_valid = None
    if args.min_valid is not None:
        min_valid = (int(np.ceil(args.min_valid * len(universe)))
                     if args.min_valid <= 1.0 else int(args.min_valid))
    frames = compute_metric_frames(
        pivot, universe, BENCHMARK, RRG_PRESETS["ETFs"]["period"],
        min_valid=min_valid)

    rc = 0
    if args.check_metrics:
        res = check_metrics(frames, DOCS_RRA, since)
        for f, n in sorted(res["fields_compared"].items()):
            print(f"  {f}: {n} compared")
        print(f"files checked: {res['files']}; "
              f"mismatches: {res['n_mismatch']}")
        for m in res["mismatches"][:50]:  # justified: bounded diff dump (≤50 lines) for operator diagnosis.
            print(f"  MISMATCH {m}")
        if not res["ok"]:
            rc = 1
        else:
            print("check-metrics: all fields replicate within rounding.")

    if args.rebuild:
        rules = load_rules(args.rules)
        clean_idx = frames["dates"]
        if since is not None:
            eval_dates = [d for d in clean_idx if d.date() >= since]
        else:
            missing = [d for d in rdates
                       if pd.Timestamp(d) not in clean_idx]
            if missing:
                print(f"WARNING: report dates absent from clean RRG "
                      f"index: {missing}")
            eval_dates = [pd.Timestamp(d) for d in rdates
                          if pd.Timestamp(d) in clean_idx]
        if len(eval_dates) < 2:
            raise ValueError("Need >= 2 evaluation dates for a backtest.")
        result = run_backtest(pivot, frames, eval_dates, rules,
                              raw_pivot=raw_pivot)
        st = result["stats"]["rra_130_30_net"]
        print(f"backtest: {len(eval_dates)} weeks, "
              f"{st['n_intervals']} intervals; net cum "
              f"{st['cum_return']:.2%}, Sharpe {st['sharpe']:.2f}, "
              f"maxDD {st['max_drawdown']:.2%}, cost drag "
              f"${st['cost_drag_total']:,.0f}")
        if not args.dry_run:
            # --out-stem (RRG-PORT-T7): a bare stem resolves under
            # docs/rra; an explicit path (tmp dirs in tests) is used
            # as-is.  The default path is byte-compatible with the
            # publish pipeline.
            if args.out_stem:
                stem = Path(args.out_stem)
                if not stem.is_absolute() and stem.parent == Path("."):
                    stem = DOCS_RRA / stem
                json_path = stem.with_suffix(".json")
                md_path = stem.with_suffix(".md")
            else:
                json_path, md_path = BACKTEST_JSON, PORTFOLIO_MD
            emit_json(result, rules, eval_dates, json_path, universe)
            emit_md(result, rules, eval_dates, md_path, universe)
            print(f"wrote {json_path}")
            print(f"wrote {md_path}")
        else:
            print("[dry-run] artifacts not written")
    return rc


if __name__ == "__main__":
    sys.exit(main())
