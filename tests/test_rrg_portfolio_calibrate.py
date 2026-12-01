"""
=============================================================================
tests/test_rrg_portfolio_calibrate.py — RRG-PORT-T2 calibrator tests
=============================================================================

Focused tests for scripts/rrg_portfolio_calibrate.py:

* grid enumeration (count, determinism, param mapping -> valid rules)
* objective ordering + parsimony selection
* rules-yaml rewrite (fitted params + version + calibrated_through +
  costs carried forward; engine ``load_rules`` accepts it)
* reproducibility — identical scoring path on synthetic metric data
  (no Flight needed, mirrors test_rrg_portfolio.py's approach)

Run: python -m pytest tests/test_rrg_portfolio_calibrate.py -x -q
=============================================================================
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

_REPO_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_REPO_ROOT))
sys.path.insert(0, str(_REPO_ROOT / "scripts"))

import rrg_portfolio as rp  # noqa: E402
import rrg_portfolio_calibrate as rc  # noqa: E402

RULES_PATH = _REPO_ROOT / "docs" / "rra" / "portfolio_rules.yaml"


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _base_rules() -> dict:
    """Seed-shaped rules dict (mirrors docs/rra/portfolio_rules.yaml)."""
    return {
        "version": "seed-test",
        "calibrated_through": None,
        "params": {
            "long_seats": 10, "short_seats": 5,
            "long_seat_base": 0.10, "long_seat_per_short": 0.006,
            "short_seat_pct": 0.06,
            "bearish_sma_weeks": 30,
            "breadth_enabled": False,
            "breadth_lagging_threshold": 0.55,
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
        },
        "costs": {"commission_per_share": 0.005, "min_commission": 1.00,
                  "max_pct_of_trade": 0.01, "slippage_bps": 5.0,
                  "short_borrow_bps_annual": 50.0},
        "families": {"fam_a": ["AAA", "BBB"]},
        "regime_overrides": {},
    }


def _stat_row(sharpe, maxdd=-0.1, turnover=0.5, eff=0, **combo):
    return {"combo": combo or {"x": 1}, "eff": eff,
            "stats": {"sharpe": sharpe, "max_drawdown": maxdd,
                      "avg_turnover_per_rebal": turnover}}


def _synthetic_inputs(n_weeks=8, tickers=("AAA", "BBB", "CCC", "DDD")):
    """Synthetic price pivot + metric frames (nobody qualifies ->
    100% park).  Mirrors test_rrg_portfolio._synthetic_backtest_inputs
    but with a longer window so the SMA-30 flag can seed."""
    idx = pd.date_range("2025-01-03", periods=n_weeks + 60, freq="W-FRI")
    cols = list(tickers) + ["SPY", "SGOV"]
    base = {t: np.linspace(100, 105 + i, len(idx))
            for i, t in enumerate(cols)}
    pivot = pd.DataFrame(base, index=idx)
    eval_dates = list(idx[-n_weeks:])
    frames = {
        "ratio": pd.DataFrame(99.0, index=idx, columns=tickers),
        "momo": pd.DataFrame(99.0, index=idx, columns=tickers),
        "ratio_prev": pd.DataFrame(99.0, index=idx, columns=tickers),
        "momo_prev": pd.DataFrame(99.0, index=idx, columns=tickers),
        "dr": pd.DataFrame(0.0, index=idx, columns=tickers),
        "dm": pd.DataFrame(0.0, index=idx, columns=tickers),
        "velocity": pd.DataFrame(0.0, index=idx, columns=tickers),
        "vel_dir": pd.DataFrame("DECELERATING", index=idx,
                                columns=tickers),
        "heading": pd.DataFrame("NE", index=idx, columns=tickers),
        "quadrant": pd.DataFrame("LAGGING", index=idx, columns=tickers),
        "quadrant_prev": pd.DataFrame("LAGGING", index=idx,
                                      columns=tickers),
        "lead_w": pd.DataFrame(0.0, index=idx, columns=tickers),
        "lag_w": pd.DataFrame(12.0, index=idx, columns=tickers),
        "consistency": pd.DataFrame(0.0, index=idx, columns=tickers),
        "lag_consistency": pd.DataFrame(100.0, index=idx,
                                        columns=tickers),
        "angle": pd.DataFrame(0.0, index=idx, columns=tickers),
        "dates": pd.DatetimeIndex(idx),
    }
    rules = _base_rules()
    return pivot, frames, eval_dates, rules


# ------------------------------------------------------------------
# Grid enumeration
# ------------------------------------------------------------------


def test_grid_enumeration_exhaustive_and_deterministic():
    combos = rc.grid_combos()
    # 4 entry combos x 2 heading x 2 depth x 3 weights x 2 delta
    # x 2 N x 2 M x 2 sma = 768
    assert len(combos) == 4 * 2 * 2 * 3 * 2 * 2 * 2 * 2
    # deterministic order + unique combos
    assert combos == rc.grid_combos()
    seen = {tuple((k, str(v)) for k, v in c.items()) for c in combos}
    assert len(seen) == len(combos)
    # every axis value appears
    for key, vals in rc.GRID.items():
        present = {c[key] for c in combos}
        assert {str(v) for v in vals} == {str(v) for v in present}


def test_combo_to_rules_maps_all_axes_and_validates(tmp_path):
    base = _base_rules()
    combo = {
        "long_mom": True, "short_mom": True,
        "heading_mode": "unfiltered",
        "min_cross_depth": 1.0,
        "rank_weights": (1.0, 0.05),
        "hysteresis_delta": 1.5,
        "rank_decay_weeks_n": 3,
        "squeeze_weeks_m": 2,
        "bearish_sma_weeks": 40,
        "breadth_enabled": True,
    }
    rules = rc.combo_to_rules(base, combo)
    p = rules["params"]
    assert p["entries"]["long_momentum_cross_ge100"] is True
    assert p["entries"]["short_momentum_cross_lt100"] is True
    assert p["entries"]["long_heading_allow"] == ["NE", "SE", "NW", "SW"]
    assert p["entries"]["short_heading_allow"] == ["NE", "SE", "NW", "SW"]
    assert p["entries"]["min_cross_depth"] == 1.0
    assert p["rank"] == {"w_velocity": 1.0, "w_consistency": 0.05,
                        "hysteresis_delta": 1.5}
    assert p["exits"]["rank_decay_weeks_n"] == 3
    assert p["exits"]["squeeze_weeks_m"] == 2
    assert p["bearish_sma_weeks"] == 40
    assert p["breadth_enabled"] is True
    assert p["breadth_lagging_threshold"] == rc.BREADTH_THETA
    # untuned params carried verbatim + base untouched
    assert p["long_seat_base"] == 0.10
    assert rules["costs"] == base["costs"]
    assert rules["families"] == base["families"]
    assert base["params"]["entries"]["long_momentum_cross_ge100"] is False
    # every grid combo produces an engine-valid rules file
    out = tmp_path / "rules.yaml"
    out.write_text(yaml.safe_dump(rules), encoding="utf-8")
    reloaded = rp.load_rules(out)
    assert reloaded["params"]["bearish_sma_weeks"] == 40


def test_combo_to_rules_breadth_defaults_off():
    base = _base_rules()
    combo = {k: v[0] for k, v in rc.GRID.items()}
    assert "breadth_enabled" not in combo
    rules = rc.combo_to_rules(base, combo)
    assert rules["params"]["breadth_enabled"] is False


# ------------------------------------------------------------------
# Objective + parsimony selection
# ------------------------------------------------------------------


def test_objective_sharpe_primary_tiebreak_maxdd_then_turnover():
    rows = [
        _stat_row(0.5, maxdd=-0.20, turnover=0.5),
        _stat_row(0.5, maxdd=-0.10, turnover=0.9),
        _stat_row(0.5, maxdd=-0.10, turnover=0.3),
        _stat_row(0.9, maxdd=-0.50, turnover=9.9),
    ]
    ranked = rc.rank_rows(rows)
    # sharpe dominates the tiebreaks
    assert ranked[0]["stats"]["sharpe"] == 0.9
    # among sharpe ties: shallower maxDD, then lower turnover
    assert ranked[1]["stats"]["avg_turnover_per_rebal"] == 0.3
    assert ranked[2]["stats"]["avg_turnover_per_rebal"] == 0.9
    assert ranked[3]["stats"]["max_drawdown"] == -0.20


def _full_combo(**over):
    c = {k: v[0] for k, v in rc.GRID.items()}
    c.update(over)
    return c


def test_choose_parsimony_prefers_report_conventions():
    conv = _full_combo(min_cross_depth=1.0, rank_decay_weeks_n=2,
                       bearish_sma_weeks=30)  # fully conventional
    exotic = _full_combo(min_cross_depth=0.0, long_mom=True,
                         short_mom=True, heading_mode="unfiltered",
                         rank_weights=(0.0, 1.0),
                         hysteresis_delta=1.5, rank_decay_weeks_n=3,
                         squeeze_weeks_m=2, bearish_sma_weeks=40,
                         breadth_enabled=True)
    rows = rc.rank_rows([
        _stat_row(1.00, eff=rc.effective_params(exotic), **exotic),
        _stat_row(0.95, eff=rc.effective_params(conv), **conv),
        _stat_row(0.50, eff=rc.effective_params(_full_combo()),
                  **_full_combo()),
    ])
    chosen, near = rc.choose(rows, band=0.10)
    assert len(near) == 2
    assert chosen["combo"] == conv
    assert chosen["eff"] == 0
    # exotic is maximally non-parsimonious
    assert rc.effective_params(exotic) == 10


def test_effective_params_convention_costs_zero():
    # first-value combo: d=0.0 (!=1.0 -> +1), N=1 (!=2 -> +1),
    # sma=20 (!=30 -> +1); everything else conventional
    assert rc.effective_params(_full_combo()) == 3
    conv = _full_combo(min_cross_depth=1.0, rank_decay_weeks_n=2,
                       bearish_sma_weeks=30)
    assert rc.effective_params(conv) == 0


# ------------------------------------------------------------------
# Rules YAML rewrite
# ------------------------------------------------------------------


def test_write_rules_yaml_fitted_version_and_costs(tmp_path):
    base = _base_rules()
    combo = _full_combo(min_cross_depth=1.0, bearish_sma_weeks=30)
    out = tmp_path / "portfolio_rules.yaml"
    rules = rc.write_rules_yaml(out, base, combo,
                                calibrated_through="2026-11-27",
                                version="cal-test-1")
    loaded = yaml.safe_load(out.read_text(encoding="utf-8"))
    assert loaded["version"] == "cal-test-1"
    assert loaded["calibrated_through"] == "2026-11-27"
    assert loaded["params"]["entries"]["min_cross_depth"] == 1.0
    # costs block carried forward verbatim
    assert loaded["costs"] == base["costs"]
    assert loaded["families"] == base["families"]
    assert loaded["regime_overrides"] == {}
    # engine validator accepts the rewritten file
    rp.load_rules(out)


def test_write_rules_yaml_does_not_mutate_base(tmp_path):
    base = _base_rules()
    combo = _full_combo(min_cross_depth=1.0)
    rc.write_rules_yaml(tmp_path / "r.yaml", base, combo,
                        "2026-11-27", "v")
    assert base["version"] == "seed-test"
    assert base["calibrated_through"] is None
    assert base["params"]["entries"]["min_cross_depth"] == 0.0


# ------------------------------------------------------------------
# Reproducibility + eval path on synthetic data (no Flight)
# ------------------------------------------------------------------


def test_eval_combo_deterministic_on_synthetic_data():
    pivot, frames, eval_dates, rules = _synthetic_inputs()
    combo = _full_combo()
    rc._init_worker(pivot, frames, None, rules, eval_dates)
    r1 = rc._eval_combo(combo)
    r2 = rc._eval_combo(combo)
    assert r1 == r2
    s = r1["stats"]
    for k in ("sharpe", "cum_return", "max_drawdown", "ann_vol",
              "hit_rate_vs_spy", "avg_turnover_per_rebal",
              "excess_sharpe_vs_spy", "spy_sharpe"):
        assert k in s
    # nobody qualifies -> 100% park -> net tracks the park instrument
    assert s["n_intervals"] == len(eval_dates) - 1


def test_eval_combo_equivalent_to_direct_engine_run():
    pivot, frames, eval_dates, rules = _synthetic_inputs()
    combo = _full_combo(min_cross_depth=1.0, hysteresis_delta=0.5,
                        bearish_sma_weeks=30)
    rc._init_worker(pivot, frames, None, rules, eval_dates)
    fast = rc._eval_combo(combo)["stats"]
    # direct engine path: no caches
    res = rp.run_backtest(pivot, frames, eval_dates,
                          rc.combo_to_rules(rules, combo))
    slow = rc.eval_stats(res)
    assert fast == slow


def test_run_grid_sequential_matches_scoring():
    pivot, frames, eval_dates, rules = _synthetic_inputs()
    combos = rc.grid_combos()[:3]
    rows = rc.run_grid(combos, pivot, frames, None, rules, eval_dates,
                       n_jobs=1)
    assert len(rows) == 3
    assert [r["combo"] for r in rows] == combos
    # repeat -> identical (deterministic)
    rows2 = rc.run_grid(combos, pivot, frames, None, rules, eval_dates,
                        n_jobs=1)
    assert rows == rows2


def test_score_frames_match_score_semantics():
    """compute_score_frames is the vectorized twin of _score: -inf on
    non-finite velocity, w_c on lag_consistency for shorts."""
    idx = pd.date_range("2025-01-03", periods=6, freq="W-FRI")
    frames = {
        "velocity": pd.DataFrame(
            {"A": [np.nan, 1.0, 2.0, 3.0, 4.0, 5.0],
             "B": [2.0, 2.0, 2.0, 2.0, 2.0, 2.0]}, index=idx),
        "consistency": pd.DataFrame(
            {"A": [0.0] * 6, "B": [50.0] * 6}, index=idx),
        "lag_consistency": pd.DataFrame(
            {"A": [25.0] * 6, "B": [75.0] * 6}, index=idx),
    }
    sf = rp.compute_score_frames(frames, 1.0, 0.5)
    assert sf["long"].loc[idx[0], "A"] == -np.inf
    assert sf["long"].loc[idx[1], "A"] == pytest.approx(1.0 + 0.0)
    assert sf["short"].loc[idx[1], "A"] == pytest.approx(1.0 + 12.5)
    assert sf["long"].loc[idx[1], "B"] == pytest.approx(2.0 + 25.0)
    assert sf["short"].loc[idx[1], "B"] == pytest.approx(2.0 + 37.5)


def test_breadth_hook_flips_flag_only_when_enabled():
    """The engine's breadth term is OR'd into the bearish flag only
    when params.breadth_enabled — default rules unaffected."""
    pivot, frames, eval_dates, rules = _synthetic_inputs()
    # synthetic universe is 100% LAGGING -> share 1.0 >= theta
    rules["params"]["breadth_enabled"] = False
    res_off = rp.run_backtest(pivot, frames, eval_dates, rules)
    assert all(not w["bearish"] for w in res_off["weeks"])
    rules["params"]["breadth_enabled"] = True
    res_on = rp.run_backtest(pivot, frames, eval_dates, rules)
    assert all(w["bearish"] for w in res_on["weeks"])
    assert all(w["park"] == "SGOV" for w in res_on["weeks"])


# ------------------------------------------------------------------
# RRG-PORT-T6 — long-window plumbing (eval-start / holdout / version)
# ------------------------------------------------------------------


def test_row_line_holdout_columns():
    """The top-k row gains two holdout cells only when a holdout
    window exists (publish Fridays after --val-end)."""
    row = {"combo": _full_combo(), "eff": 0,
           "stats": {"sharpe": 1.0, "cum_return": 0.10,
                     "max_drawdown": -0.05,
                     "avg_turnover_per_rebal": 0.5},
           "holdout": {"sharpe": -0.5, "cum_return": -0.02}}
    line = rc._row_line(1, row, has_holdout=True)
    assert line.count("|") == 14          # 13 cols incl. 2 holdout
    assert "-0.50" in line and "-2.0%" in line
    plain = rc._row_line(1, row)
    assert plain.count("|") == 12         # holdout cells absent


def test_write_rules_yaml_window_desc(tmp_path):
    """The header records the actual train/validate window (the
    long-window re-fit must not claim the 2026 T2 window)."""
    base = _base_rules()
    out = tmp_path / "portfolio_rules.yaml"
    rc.write_rules_yaml(out, base, _full_combo(), "2026-12-04",
                        "cal-2.0",
                        window_desc="train 2015-01-02..2023-12-29 "
                                    "(469 wks), validate 2024-01-05.."
                                    "2026-05-08 (122 wks)")
    text = out.read_text(encoding="utf-8")
    assert "train 2015-01-02..2023-12-29" in text.split("\n")[3]
    loaded = yaml.safe_load(text)
    assert loaded["version"] == "cal-2.0"
    assert loaded["calibrated_through"] == "2026-12-04"
    rp.load_rules(out)
