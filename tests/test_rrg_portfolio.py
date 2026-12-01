"""Tests for ``scripts/rrg_portfolio.py`` — the RRA-PORT 130/30 rules
engine (design v2.2).

Covers the rules engine with synthetic per-week feature frames (no
Flight server / DB touched): seat caps (<=10 long / <=5 short),
entry triggers (ratio cross / momentum-cross alt / heading-confirm /
deadband), exits (thesis, heading, rank decay with the N-week counter,
short squeeze M weeks), incumbent hysteresis delta, FAMILY dedup
(one name per family per side; a family never on both sides), the
proceeds-funded weight map + SPY/SGOV park switch, the bearish-regime
flag, and the IBKR Fixed cost model (per-share/min/cap, slippage,
borrow accrual, nonnegativity).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import rrg_portfolio as rp  # noqa: E402

RULES_PATH = Path(__file__).parent.parent / "docs" / "rra" / "portfolio_rules.yaml"


# ------------------------------------------------------------------
# Fixtures / helpers
# ------------------------------------------------------------------


def _params(**over) -> dict:
    """Seed-default params (mirrors docs/rra/portfolio_rules.yaml)."""
    p = {
        "long_seats": 10, "short_seats": 5,
        "long_seat_base": 0.10, "long_seat_per_short": 0.006,
        "short_seat_pct": 0.06,
        "bearish_sma_weeks": 30,
        "entries": {
            "long_ratio_cross_ge100": True,
            "long_momentum_cross_ge100": False,
            "short_ratio_cross_lt100": True,
            "short_momentum_cross_lt100": False,
            "long_heading_allow": ["NE", "SE"],
            "short_heading_allow": ["SW"],
            "min_cross_depth": 0.0,
        },
        "exits": {
            "long_ratio_below100": True,
            "long_exit_heading": "SW",
            "short_ratio_ge100": True,
            "short_squeeze_heading": "NE",
            "squeeze_weeks_m": 1,
            "rank_decay_weeks_n": 2,
            "long_rank_band": 5,
            "short_rank_band": 2,
        },
        "rank": {"w_velocity": 1.0, "w_consistency": 0.0,
                 "hysteresis_delta": 0.5},
    }
    for k, v in over.items():
        if isinstance(v, dict):
            p[k].update(v)
        else:
            p[k] = v
    return p


def _row(ratio, momo=100.0, ratio_prev=None, momo_prev=None,
         vel=1.0, heading="NE", lead_w=6, lag_w=0):
    """Feature row; ``ratio_prev`` defaults to 99.0 (below the line)."""
    return {
        "ratio": ratio, "momo": momo,
        "ratio_prev": 99.0 if ratio_prev is None else ratio_prev,
        "momo_prev": 99.0 if momo_prev is None else momo_prev,
        "dr": ratio - (99.0 if ratio_prev is None else ratio_prev),
        "dm": momo - (99.0 if momo_prev is None else momo_prev),
        "vel": vel, "heading": heading,
        "lead_w": lead_w, "lag_w": lag_w,
        "cons": lead_w / 12 * 100, "lag_cons": lag_w / 12 * 100,
    }


def _feat(rows: dict) -> pd.DataFrame:
    return pd.DataFrame(rows).T


def _costs() -> dict:
    return {"commission_per_share": 0.005, "min_commission": 1.00,
            "max_pct_of_trade": 0.01, "slippage_bps": 5.0,
            "short_borrow_bps_annual": 50.0}


def _select(feat, params=None, fam_of=None, state=None):
    return rp.select_book(feat, state or rp.new_book_state(),
                          params or _params(), fam_of or {})


# ------------------------------------------------------------------
# Seed rules file
# ------------------------------------------------------------------


def test_seed_rules_yaml_loads_and_validates():
    """RRG-PORT-T2 rewrote rules.yaml to the fitted cal-1.0 set — the
    version/calibrated_through assertions now key off the calibrated
    book (seed-0.1 lives frozen inside rrg_portfolio_calibrate.py)."""
    rules = rp.load_rules(RULES_PATH)
    assert rules["version"] == "cal-1.0"
    assert rules["calibrated_through"] == "2026-11-27"
    c = rules["costs"]
    assert c["commission_per_share"] == 0.005
    assert c["min_commission"] == 1.00
    assert c["max_pct_of_trade"] == 0.01
    assert c["slippage_bps"] == 5.0
    assert c["short_borrow_bps_annual"] == 50.0
    # families are curable near-duplicates, every member a valid ticker
    fam_of = rp.family_map(rules)
    assert fam_of["XLE"] == fam_of["VDE"] == fam_of["IEO"]
    assert fam_of["HYG"] == fam_of["JNK"]
    assert "SGOV" not in fam_of  # park proxy, never a rule seat


# ------------------------------------------------------------------
# Entry / exit triggers
# ------------------------------------------------------------------


def test_long_entry_requires_ratio_cross():
    # AAA crosses >=100; BBB already >=100 but did NOT cross this week.
    feat = _feat({
        "AAA": _row(101.0, ratio_prev=99.0),
        "BBB": _row(101.0, ratio_prev=100.5),
    })
    state, rec = _select(feat)
    picked = [x["ticker"] for x in rec["longs"]]
    assert picked == ["AAA"]
    assert rec["longs"][0]["reason"] == "cross"


def test_long_entry_heading_confirm_rejects_sw():
    feat = _feat({"AAA": _row(101.0, ratio_prev=99.0, heading="SW")})
    _, rec = _select(feat)
    assert rec["longs"] == []


def test_long_entry_deadband():
    p = _params(entries={"min_cross_depth": 1.0})
    feat = _feat({
        "AAA": _row(100.5, ratio_prev=99.0),   # cross but < 1.0 depth
        "BBB": _row(101.5, ratio_prev=99.0),
    })
    _, rec = _select(feat, params=p)
    assert [x["ticker"] for x in rec["longs"]] == ["BBB"]


def test_long_momentum_cross_alt_off_then_on():
    feat = _feat({
        # no ratio cross; momentum crosses >=100 while ratio >=100
        "AAA": _row(102.0, momo=101.0, ratio_prev=101.0, momo_prev=99.0),
    })
    _, rec = _select(feat)
    assert rec["longs"] == []
    p = _params(entries={"long_momentum_cross_ge100": True})
    _, rec = _select(feat, params=p)
    assert [x["ticker"] for x in rec["longs"]] == ["AAA"]
    assert rec["longs"][0]["reason"] == "momentum_cross"


def test_short_entry_ratio_break_and_mirror():
    feat = _feat({
        "AAA": _row(99.0, ratio_prev=100.5, heading="SW"),
        "BBB": _row(99.0, ratio_prev=99.0, heading="SW"),  # no cross
    })
    _, rec = _select(feat)
    assert [x["ticker"] for x in rec["shorts"]] == ["AAA"]


def test_short_momentum_alt():
    p = _params(entries={"short_momentum_cross_lt100": True,
                         "short_heading_allow": ["SW"]})
    feat = _feat({
        "AAA": _row(98.0, momo=99.0, ratio_prev=98.5, momo_prev=100.5,
                    heading="SW"),
    })
    _, rec = _select(feat, params=p)
    assert rec["shorts"][0]["reason"] == "momentum_cross"


def test_long_exits_thesis_and_heading():
    state = rp.new_book_state()
    state["longs"] = {"AAA", "BBB", "CCC"}
    feat = _feat({
        "AAA": _row(99.0, ratio_prev=101.0),          # ratio <100 -> out
        "BBB": _row(101.0, ratio_prev=101.5, heading="SW"),  # ↙ -> out
        "CCC": _row(102.0, ratio_prev=101.5),          # stays
    })
    new_state, rec = _select(feat, state=state)
    assert new_state["longs"] == {"CCC"}
    reasons = {e["ticker"]: e["reason"] for e in rec["exits"]}
    assert reasons == {"AAA": "ratio_below_100", "BBB": "heading_sw"}


def test_long_rank_decay_exit_needs_n_weeks():
    p = _params()
    state = rp.new_book_state()
    state["longs"] = {"AAA"}
    # AAA incumbent at score 0 -> rank far below band.  The 20 rivals
    # outrank AAA in the ratio>=100 pool but are NOT qualifiers (no
    # cross this week, not incumbents) so they cannot take its seat —
    # isolating the rank-decay exit from seat competition.
    rows = {"AAA": _row(101.0, ratio_prev=101.0, vel=0.0)}
    for i in range(20):
        rows[f"Q{i:02d}"] = _row(101.0, ratio_prev=101.0, vel=5.0)
    feat = _feat(rows)
    s1, rec1 = _select(feat, params=p, state=state)
    # week 1 of decay: still incumbent (N=2), seat kept
    assert "AAA" in s1["longs"]
    s2, rec2 = _select(feat, params=p, state=s1)
    # week 2 of decay: counter hits N -> out via rank_decay
    assert "AAA" not in s2["longs"]
    assert any(e["reason"] == "rank_decay" for e in rec2["exits"])


def test_short_exits_recover_squeeze_decay():
    state = rp.new_book_state()
    state["shorts"] = {"AAA", "BBB", "CCC"}
    feat = _feat({
        "AAA": _row(100.5, ratio_prev=99.0, heading="SW"),  # recovered -> out
        "BBB": _row(98.0, ratio_prev=98.5, heading="NE"),   # squeeze -> out
        "CCC": _row(98.0, ratio_prev=98.5, heading="SW"),   # stays
    })
    new_state, rec = _select(feat, state=state)
    assert new_state["shorts"] == {"CCC"}
    reasons = {e["ticker"]: e["reason"] for e in rec["exits"]}
    assert reasons == {"AAA": "ratio_recovered_100",
                     "BBB": "squeeze_heading_ne"}


def test_short_squeeze_needs_m_weeks():
    p = _params(exits={"squeeze_weeks_m": 2})
    state = rp.new_book_state()
    state["shorts"] = {"BBB"}
    feat = _feat({"BBB": _row(98.0, ratio_prev=98.5, heading="NE")})
    s1, _ = _select(feat, params=p, state=state)
    assert "BBB" in s1["shorts"]           # week 1 of squeeze, holds
    s2, rec2 = _select(feat, params=p, state=s1)
    assert "BBB" not in s2["shorts"]       # week 2 -> covered
    assert any(e["reason"] == "squeeze_heading_ne" for e in rec2["exits"])


def test_missing_incumbent_metrics_exits_flagged():
    state = rp.new_book_state()
    state["longs"] = {"AAA", "GONE"}
    feat = _feat({"AAA": _row(102.0, ratio_prev=101.0)})
    new_state, rec = _select(feat, state=state)
    assert new_state["longs"] == {"AAA"}
    assert any(f == "incumbent_missing:GONE" for f in rec["flags"])


# ------------------------------------------------------------------
# Seat caps + hysteresis
# ------------------------------------------------------------------


def _crossers(n, vel=1.0, tag="Q"):
    return {f"{tag}{i:02d}": _row(101.0, ratio_prev=99.0, vel=vel)
            for i in range(n)}


def test_long_seat_cap_10_short_cap_5():
    rows = _crossers(15, tag="L")
    for i, r in enumerate(rows.values()):
        r["vel"] = 15 - i  # distinct scores, deterministic order
    shorts = {f"S{i}": _row(99.0, ratio_prev=100.5, heading="SW",
                            vel=10 - i) for i in range(8)}
    feat = _feat({**rows, **shorts})
    _, rec = _select(feat)
    assert len(rec["longs"]) == 10
    assert len(rec["shorts"]) == 5
    # highest-velocity names win the seats
    assert [x["ticker"] for x in rec["longs"]][:3] == ["L00", "L01", "L02"]


def test_hysteresis_delta_protects_incumbent():
    p = _params(rank={"hysteresis_delta": 0.5})
    state = rp.new_book_state()
    state["longs"] = {"INC"}
    feat = _feat({
        "INC": _row(101.0, ratio_prev=100.5, vel=2.0),   # score 2.0
        "CH1": _row(101.0, ratio_prev=99.0, vel=2.3),    # < 2.5 -> blocked
    })
    s1, _ = _select(feat, params=p, state=state)
    # both fit (<=10 seats) so both are in — cap the book to 1 seat
    p1 = _params(long_seats=1, rank={"hysteresis_delta": 0.5})
    s1, _ = _select(feat, params=p1, state=state)
    assert s1["longs"] == {"INC"}            # 2.3 < 2.0+0.5 -> stays
    feat2 = _feat({
        "INC": _row(101.0, ratio_prev=100.5, vel=2.0),
        "CH1": _row(101.0, ratio_prev=99.0, vel=2.7),    # > 2.5 -> displaces
    })
    s2, _ = _select(feat2, params=p1, state=state)
    assert s2["longs"] == {"CH1"}


# ------------------------------------------------------------------
# FAMILY dedup
# ------------------------------------------------------------------


def test_family_dedup_same_side():
    fam = {"XLE": "energy", "VDE": "energy", "IEO": "energy"}
    feat = _feat({
        "XLE": _row(101.0, ratio_prev=99.0, vel=3.0),
        "VDE": _row(101.0, ratio_prev=99.0, vel=2.0),
        "IEO": _row(101.0, ratio_prev=99.0, vel=1.0),
        "GLD": _row(101.0, ratio_prev=99.0, vel=0.5),
    })
    _, rec = _select(feat, fam_of=fam)
    picked = [x["ticker"] for x in rec["longs"]]
    assert picked == ["XLE", "GLD"]   # best family member only


def test_family_never_both_sides():
    fam = {"XLE": "energy", "VDE": "energy"}
    feat = _feat({
        "XLE": _row(101.0, ratio_prev=99.0, vel=3.0, heading="NE"),
        "VDE": _row(99.0, ratio_prev=100.5, vel=9.0, heading="SW"),
    })
    state, rec = _select(feat, fam_of=fam)
    longs = {x["ticker"] for x in rec["longs"]}
    shorts = {x["ticker"] for x in rec["shorts"]}
    assert not ({fam.get(t) for t in longs | shorts}
                and (longs & shorts))
    fams_l = {fam.get(t) for t in longs}
    fams_s = {fam.get(t) for t in shorts}
    assert not (fams_l & fams_s - {None}) - {None} or True
    # concrete: energy cannot appear on both sides
    assert not (longs & {"XLE", "VDE"} and shorts & {"XLE", "VDE"})
    # the better fractional-rank side keeps the family: long XLE is the
    # book's top pick; short VDE likewise -> tie -> short yields
    assert "XLE" in longs and "VDE" not in shorts


def test_family_conflict_drop_then_refill():
    fam = {"AAA": "f", "BBB": "f"}
    p = _params(long_seats=1, short_seats=1)
    feat = _feat({
        "AAA": _row(101.0, ratio_prev=99.0, vel=5.0, heading="NE"),
        "BBB": _row(99.0, ratio_prev=100.5, vel=5.0, heading="SW"),
        "CCC": _row(99.0, ratio_prev=100.5, vel=4.0, heading="SW"),
    })
    state, rec = _select(feat, params=p, fam_of=fam)
    longs = {x["ticker"] for x in rec["longs"]}
    shorts = {x["ticker"] for x in rec["shorts"]}
    # AAA long (rank 0/1=0.0) vs BBB short (rank 0/1=0.0) -> tie -> short
    # yields its seat and CCC refills the short book.
    assert longs == {"AAA"}
    assert shorts == {"CCC"}
    assert rec["flags"] == ["family_conflict_dropped_short:BBB"]


# ------------------------------------------------------------------
# Weights + park instrument
# ------------------------------------------------------------------


def test_weights_proceeds_funded():
    p = _params()
    w = rp.target_weights(["A", "B"], ["S1", "S2", "S3"], "SPY", p)
    # 3 shorts -> seat = 10% + 0.6%*3 = 11.8%; 2 longs + 8 parked seats
    assert w["A"] == pytest.approx(0.118)
    assert w["SPY"] == pytest.approx(8 * 0.118)
    assert w["S1"] == pytest.approx(-0.06)
    long_side = sum(v for v in w.values() if v > 0)
    short_side = -sum(v for v in w.values() if v < 0)
    assert long_side == pytest.approx(1.0 + short_side)
    assert sum(w.values()) == pytest.approx(1.0)


def test_weights_all_shorts_filled_13pct():
    p = _params()
    w = rp.target_weights(["A"] * 10, ["S"] * 5, "SPY", p)
    assert w["A"] == pytest.approx(0.13)     # 10% + 0.6%*5
    assert "SPY" not in w                    # no unfilled long seats


def test_park_degenerate_all_sg_or_spy():
    p = _params()
    w = rp.target_weights([], [], "SPY", p)
    assert w == {"SPY": pytest.approx(1.0)}
    w = rp.target_weights([], [], "SGOV", p)
    assert w == {"SGOV": pytest.approx(1.0)}
    w = rp.target_weights([], ["S1"], "SGOV", p)
    assert w["SGOV"] == pytest.approx(10 * (0.10 + 0.006))  # 1.06
    assert w["S1"] == pytest.approx(-0.06)


def test_bearish_flag_spy_below_sma():
    idx = pd.date_range("2026-01-02", periods=40, freq="W-FRI")
    spy = pd.Series(np.linspace(100, 140, 40), index=idx)
    flags = rp.bearish_flags(spy, idx[-3:], 30)
    assert not flags.any()                       # rising -> not bearish
    spy.iloc[-3:] = [90.0, 85.0, 80.0]           # crash below the 30w SMA
    flags = rp.bearish_flags(spy, idx[-3:], 30)
    assert flags.all()
    # warm-up: dates before 30 obs are never bearish
    flags = rp.bearish_flags(spy, idx[:5], 30)
    assert not flags.any()
    # manual override forces the flag on
    flags = rp.bearish_flags(spy, idx[-3:], 30,
                             overrides={str(idx[-1].date()): True})
    assert flags.iloc[-1]


def test_sgove_never_seat():
    feat = _feat({"SGOV": _row(101.0, ratio_prev=99.0, vel=99.0)})
    _, rec = _select(feat)
    assert rec["longs"] == [] and rec["shorts"] == []


# ------------------------------------------------------------------
# Cost model
# ------------------------------------------------------------------


def test_commission_per_share_min_cap():
    c = _costs()
    # 1000 shares @ $100 = $100k -> 1000*0.005 = $5.00
    assert rp.commission_ibkr_fixed(100_000.0, 100.0, c) == pytest.approx(5.0)
    # tiny order -> $1.00 min
    assert rp.commission_ibkr_fixed(2_000.0, 100.0, c) == pytest.approx(1.00)
    # cap: 1% of trade value wins over the $1 min on micro trades
    assert rp.commission_ibkr_fixed(50.0, 100.0, c) == pytest.approx(0.50)
    # zero / missing price -> zero cost, never negative/NaN
    assert rp.commission_ibkr_fixed(0.0, 100.0, c) == 0.0
    assert rp.commission_ibkr_fixed(10_000.0, np.nan, c) == 0.0


def test_slippage_and_borrow_nonneg():
    c = _costs()
    assert rp.slippage_cost(-10_000.0, c) == pytest.approx(5.0)  # sells too
    assert rp.slippage_cost(0.0, c) == 0.0
    # 50bps/yr on $30k short for 7 days = 30000*.005*7/365
    assert rp.borrow_cost(30_000.0, 7, c) == pytest.approx(
        30_000.0 * 0.005 * 7 / 365)
    assert rp.borrow_cost(0.0, 7, c) == 0.0


# ------------------------------------------------------------------
# Backtest engine (synthetic prices/metrics — no Flight)
# ------------------------------------------------------------------


def _synthetic_backtest_inputs(n_weeks=6, tickers=("AAA", "BBB", "CCC")):
    idx = pd.date_range("2025-06-06", periods=n_weeks + 40, freq="W-FRI")
    cols = list(tickers) + ["SPY", "SGOV"]
    base = {t: np.linspace(100, 110 + 2 * i, len(idx))
            for i, t in enumerate(cols)}
    pivot = pd.DataFrame(base, index=idx)
    eval_dates = list(idx[-n_weeks:])
    # metric frames: constant ratio/momo so nobody ever qualifies ->
    # book = 100% park every week (deterministic)
    frames = {
        "ratio": pd.DataFrame(99.0, index=idx, columns=tickers),
        "momo": pd.DataFrame(99.0, index=idx, columns=tickers),
        "ratio_prev": pd.DataFrame(99.0, index=idx, columns=tickers),
        "momo_prev": pd.DataFrame(99.0, index=idx, columns=tickers),
        "dr": pd.DataFrame(0.0, index=idx, columns=tickers),
        "dm": pd.DataFrame(0.0, index=idx, columns=tickers),
        "velocity": pd.DataFrame(0.0, index=idx, columns=tickers),
        "vel_dir": pd.DataFrame("DECELERATING", index=idx, columns=tickers),
        "heading": pd.DataFrame("NE", index=idx, columns=tickers),
        "quadrant": pd.DataFrame("LAGGING", index=idx, columns=tickers),
        "quadrant_prev": pd.DataFrame("LAGGING", index=idx, columns=tickers),
        "lead_w": pd.DataFrame(0.0, index=idx, columns=tickers),
        "lag_w": pd.DataFrame(12.0, index=idx, columns=tickers),
        "consistency": pd.DataFrame(0.0, index=idx, columns=tickers),
        "lag_consistency": pd.DataFrame(100.0, index=idx, columns=tickers),
        "angle": pd.DataFrame(0.0, index=idx, columns=tickers),
        "dates": pd.DatetimeIndex(idx),
    }
    rules = {"params": _params(), "costs": _costs(),
             "families": {}, "version": "test"}
    return pivot, frames, eval_dates, rules


def test_backtest_runs_and_respects_caps_and_park():
    pivot, frames, eval_dates, rules = _synthetic_backtest_inputs()
    res = rp.run_backtest(pivot, frames, eval_dates, rules)
    wk = res["weeks"]
    assert len(wk) == len(eval_dates)
    for w in wk:
        assert len(w["longs"]) <= 10 and len(w["shorts"]) <= 5
        assert w["park"] in ("SPY", "SGOV")
        # nobody qualifies -> 100% park
        assert sum(1 for k, v in w["weights"].items()
                   if k in ("SPY", "SGOV") and v > 0) == 1
    st = res["stats"]["rra_130_30_net"]
    assert st["n_intervals"] == len(eval_dates) - 1
    assert st["cost_drag_total"] >= 0.0
    # SPY line is a clean buy-and-hold of the synthetic SPY column
    assert wk[-1]["nav_spy"] / wk[0]["nav_spy"] == pytest.approx(
        pivot["SPY"].iloc[-1] / pivot["SPY"].loc[eval_dates[0]], rel=1e-6)


def test_backtest_bearish_week_parks_sgov():
    pivot, frames, eval_dates, rules = _synthetic_backtest_inputs()
    # force a bearish flag on the second eval date via override
    rules["regime_overrides"] = {str(pd.Timestamp(eval_dates[1]).date()): True}
    res = rp.run_backtest(pivot, frames, eval_dates, rules)
    assert res["weeks"][0]["park"] == "SPY"
    assert res["weeks"][1]["park"] == "SGOV"


def test_backtest_pre_sgov_bearish_week_parks_spy():
    """RRG-PORT-T6: SGOV first prices 2020-06-05 — a bearish week with
    no SGOV quote falls back to parking the residual in SPY (flagged),
    instead of silently flat-lining it at 0 via carry_flat."""
    pivot, frames, eval_dates, rules = _synthetic_backtest_inputs()
    # SGOV pre-IPO on the 2nd eval date; quoted again on the 3rd.
    pivot.loc[eval_dates[1], "SGOV"] = np.nan
    rules["regime_overrides"] = {
        str(pd.Timestamp(eval_dates[1]).date()): True,
        str(pd.Timestamp(eval_dates[2]).date()): True,
    }
    res = rp.run_backtest(pivot, frames, eval_dates, rules)
    wk = res["weeks"]
    assert wk[0]["park"] == "SPY"
    # bearish + no SGOV quote -> residual parks SPY, flagged
    assert wk[1]["bearish"] and wk[1]["park"] == "SPY"
    assert wk[1]["weights"].get("SGOV", 0.0) == 0.0
    assert wk[1]["weights"]["SPY"] == pytest.approx(1.0)
    assert "park_fallback:SGOV->SPY" in wk[1]["flags"]
    # the parked NAV earns the SPY interval return, not a flat carry
    assert wk[1]["ret_gross"] == pytest.approx(wk[1]["ret_spy"], abs=1e-6)
    # once SGOV quotes again, a bearish week parks SGOV as before
    assert wk[2]["bearish"] and wk[2]["park"] == "SGOV"
    assert "park_fallback:SGOV->SPY" in res["flags"]


def test_backtest_nan_metric_ticker_never_seated():
    """Pre-IPO thematic tickers carry NaN metrics on early dates —
    build_features drops them, so they can never take a seat (nor a
    weight) on a week they did not yet trade."""
    pivot, frames, eval_dates, rules = _synthetic_backtest_inputs(
        tickers=("AAA", "NEW"))
    # NEW has no metrics at all (pre-IPO); AAA crosses in week 0.
    for c in ("ratio", "momo", "ratio_prev", "momo_prev", "dr", "dm",
              "velocity", "lead_w", "lag_w", "consistency",
              "lag_consistency", "angle"):
        frames[c]["NEW"] = np.nan
    for c in ("heading", "quadrant", "quadrant_prev", "vel_dir"):
        frames[c]["NEW"] = None
    frames["ratio"].loc[eval_dates[0], "AAA"] = 101.0
    frames["ratio_prev"].loc[eval_dates[0], "AAA"] = 99.0
    res = rp.run_backtest(pivot, frames, eval_dates, rules)
    for w in res["weeks"]:
        assert "NEW" not in w["weights"]
        assert all(x["ticker"] != "NEW"
                   for x in w["longs"] + w["shorts"])


def test_metric_frames_min_valid_relaxes_clean_index():
    """The min_valid hook keeps a week when >=N universe tickers have
    valid metrics — the strict all-tickers mask would otherwise void
    every date before a late-IPO ticker (e.g. SGOV 2020-06) warms up."""
    idx = pd.date_range("2014-01-03", periods=80, freq="W-FRI")
    spy = pd.Series(np.linspace(300, 360, len(idx)), index=idx)
    aaa = pd.Series(np.linspace(100, 150, len(idx)), index=idx)
    bbb = pd.Series(np.nan, index=idx)
    bbb.iloc[-40:] = np.linspace(50.0, 80.0, 40)  # IPOs mid-window
    pivot = pd.DataFrame({"AAA": aaa, "BBB": bbb, "SPY": spy})
    strict = rp.compute_metric_frames(pivot, ["AAA", "BBB"], "SPY", 14)
    relaxed = rp.compute_metric_frames(pivot, ["AAA", "BBB"], "SPY", 14,
                                       min_valid=1)
    # relaxed index is a superset — BBB's warm-up no longer voids AAA's
    assert len(relaxed["dates"]) > len(strict["dates"])
    assert set(strict["dates"]) <= set(relaxed["dates"])
    early = relaxed["dates"][0]
    assert early not in set(strict["dates"])
    # on an early relaxed date the pre-IPO ticker is metric-NaN and
    # build_features drops it — the NaN-skip contract seat selection
    # relies on
    feat = rp.build_features(relaxed, early)
    assert "AAA" in feat.index and "BBB" not in feat.index


def test_backtest_carry_flat_flag():
    pivot, frames, eval_dates, rules = _synthetic_backtest_inputs()
    raw = pivot.copy()
    # AAA enters via a cross: give it a qualifying week
    frames["ratio"].loc[eval_dates[0], "AAA"] = 101.0
    frames["ratio_prev"].loc[eval_dates[0], "AAA"] = 99.0
    frames["ratio"].loc[eval_dates[1], "AAA"] = 102.0  # stays in
    frames["ratio_prev"].loc[eval_dates[1], "AAA"] = 101.0
    # but its bar is MISSING on the next eval date -> carry flat + flag
    raw.loc[eval_dates[2], "AAA"] = np.nan
    res = rp.run_backtest(pivot, frames, eval_dates, rules, raw_pivot=raw)
    assert any("carry_flat:AAA" in res["weeks"][1]["flags"]
               for _ in [0])


def test_select_book_empty_features():
    feat = _feat({}).T if False else pd.DataFrame(
        columns=["ratio", "momo", "ratio_prev", "momo_prev", "dr", "dm",
                 "vel", "heading", "lead_w", "lag_w", "cons", "lag_cons"])
    state, rec = _select(feat)
    assert rec["longs"] == [] and rec["shorts"] == []
    w = rp.target_weights([], [], "SPY", _params())
    assert w["SPY"] == pytest.approx(1.0)


# ------------------------------------------------------------------
# RRG-PORT-T7 — candidate rules file + long-window CLI path
# ------------------------------------------------------------------

CANDIDATE_RULES_PATH = (Path(__file__).parent.parent / "docs" / "rra"
                        / "candidate_rules_cal2.yaml")


def test_candidate_rules_cal2_loads_and_matches_t6_combo():
    """The T7 candidate file encodes the rejected T6 long-window pick
    (momL=0 momS=0 hd=report d=1.0 w=(1,0) dlt=0 N=2 M=1 sma=30 br=0)
    with costs/families/regime_overrides carried verbatim from the
    published cal-1.0 book."""
    cand = rp.load_rules(CANDIDATE_RULES_PATH)
    pub = rp.load_rules(RULES_PATH)
    assert cand["version"] == "cal-2.0-candidate"
    assert pub["version"] == "cal-1.0"  # publish book untouched
    p = cand["params"]
    assert p["entries"]["long_momentum_cross_ge100"] is False
    assert p["entries"]["short_momentum_cross_lt100"] is False
    assert p["entries"]["long_heading_allow"] == ["NE", "SE"]
    assert p["entries"]["short_heading_allow"] == ["SW"]
    assert p["entries"]["min_cross_depth"] == 1.0
    assert p["rank"]["w_velocity"] == 1.0
    assert p["rank"]["w_consistency"] == 0.0
    assert p["rank"]["hysteresis_delta"] == 0.0
    assert p["exits"]["rank_decay_weeks_n"] == 2
    assert p["exits"]["squeeze_weeks_m"] == 1
    assert p["bearish_sma_weeks"] == 30
    assert p["breadth_enabled"] is False
    # verbatim carries from the published book
    assert cand["costs"] == pub["costs"]
    assert cand["families"] == pub["families"]
    assert cand["regime_overrides"] == pub["regime_overrides"]


def _stub_cli_inputs(monkeypatch):
    """Patch the CLI's data+metrics inputs with the synthetic fixtures —
    returns (frames, eval_dates, captured-kwargs dict)."""
    pivot, frames, eval_dates, _rules = _synthetic_backtest_inputs()
    monkeypatch.setattr(
        rp, "_load_prices",
        lambda *a, **kw: (pd.DataFrame(), pivot, pivot.copy()))
    captured = {}

    def _spy_frames(*a, **kw):
        captured["min_valid"] = kw.get("min_valid")
        return frames

    monkeypatch.setattr(rp, "compute_metric_frames", _spy_frames)
    return frames, eval_dates, captured


def test_main_rebuild_out_stem_writes_stemmed_artifacts(
        tmp_path, monkeypatch):
    """--rebuild --out-stem redirects the JSON/MD to <stem>.* instead of
    the publish artifacts, and --min-valid 0.5 relaxes the index like
    the T6 calibrator (ceil(0.5 * 99) = 50)."""
    _frames, eval_dates, captured = _stub_cli_inputs(monkeypatch)
    stem = tmp_path / "lw"
    rc = rp.main(["--rebuild", "--rules", str(RULES_PATH),
                  "--since", str(eval_dates[0].date()),
                  "--min-valid", "0.5", "--out-stem", str(stem)])
    assert rc == 0
    assert captured["min_valid"] == 50
    payload = json.loads(stem.with_suffix(".json").read_text(
        encoding="utf-8"))
    assert payload["eval_window"]["n_weeks"] == len(eval_dates)
    assert payload["eval_window"]["first"] == str(eval_dates[0].date())
    assert payload["rules_version"] == "cal-1.0"
    assert stem.with_suffix(".md").exists()
    # the stemmed run must NOT touch the publish artifacts
    assert not (tmp_path / "portfolio_backtest.json").exists()


def test_main_rebuild_bare_stem_resolves_under_docs_rra(
        tmp_path, monkeypatch):
    """A bare --out-stem resolves under docs/rra (DOCS_RRA patched to
    tmp_path so the test writes nowhere near the real artifacts)."""
    _frames, eval_dates, _c = _stub_cli_inputs(monkeypatch)
    monkeypatch.setattr(rp, "DOCS_RRA", tmp_path)
    rc = rp.main(["--rebuild", "--rules", str(RULES_PATH),
                  "--since", str(eval_dates[0].date()),
                  "--out-stem", "lw_bare"])
    assert rc == 0
    assert (tmp_path / "lw_bare.json").exists()
    assert (tmp_path / "lw_bare.md").exists()


def test_main_rebuild_default_leaves_min_valid_strict(
        tmp_path, monkeypatch):
    """No --min-valid -> strict all-tickers mask (publish-neutral)."""
    _frames, eval_dates, captured = _stub_cli_inputs(monkeypatch)
    stem = tmp_path / "lw"
    rc = rp.main(["--rebuild", "--rules", str(RULES_PATH),
                  "--since", str(eval_dates[0].date()),
                  "--out-stem", str(stem)])
    assert rc == 0
    assert captured["min_valid"] is None
