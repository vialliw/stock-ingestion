"""Tests for ``scripts/rra_signal_study.py`` — the RRG-EDGE-T1
signal-efficacy event study.

All tests run on small synthetic frames — no Flight server / DB is
touched (the real-data run lives behind the script's ``main``).

Covers: directed quadrant-transition extraction, rs_ratio/rs_momentum
100-cross detection (incl. the alt-entry variant), heading flips
(prev must exist and differ), quadrant residence + vel_dir state
masks, lead_w persistence buckets, forward-return horizon masking at
the series end, excess-vs-SPY construction, and the baseline/summary
statistics (n, mean, hit rate, t-stat).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import rra_signal_study as rs  # noqa: E402


# ------------------------------------------------------------------
# Synthetic fixtures
# ------------------------------------------------------------------

DATES = pd.to_datetime(
    ["2024-01-05", "2024-01-12", "2024-01-19", "2024-01-26",
     "2024-02-02", "2024-02-09"])
TICKERS = ["AAA", "BBB"]


def _frame(fill=np.nan) -> pd.DataFrame:
    return pd.DataFrame(fill, index=DATES, columns=TICKERS,
                        dtype=object)


def _num_frame(fill=np.nan) -> pd.DataFrame:
    return pd.DataFrame(fill, index=DATES, columns=TICKERS,
                        dtype=float)


def make_frames(**over) -> dict:
    """Minimal frames dict with every key build_event_masks reads."""
    frames = {
        "ratio": _num_frame(100.0), "momo": _num_frame(100.0),
        "ratio_prev": _num_frame(100.0), "momo_prev": _num_frame(100.0),
        "quadrant": _frame("LEADING"), "quadrant_prev": _frame("LEADING"),
        "heading": _frame("NE"), "vel_dir": _frame("ACCELERATING"),
        "velocity": _num_frame(1.0), "lead_w": _num_frame(6.0),
        "lag_w": _num_frame(6.0),
        "dates": DATES,
    }
    frames.update(over)
    return frames


def make_pivot(prices: dict) -> pd.DataFrame:
    return pd.DataFrame(prices, index=DATES)


# ------------------------------------------------------------------
# Event-mask tests
# ------------------------------------------------------------------


class TestTransitions:
    def test_directed_pairs_fire_at_right_cells(self):
        quad = _frame("LEADING")
        # AAA: IMPROVING -> LEADING at week 2, LEADING -> WEAKENING at 5.
        quad["AAA"] = ["IMPROVING", "LEADING", "LEADING", "LEADING",
                       "WEAKENING", "LAGGING"]
        frames = make_frames(quadrant=quad, quadrant_prev=quad.shift(1))
        masks = rs.build_event_masks(frames)["transitions"]

        m = masks["IMPROVING→LEADING"]
        assert int(m.to_numpy().sum()) == 1
        assert bool(m.loc[DATES[1], "AAA"])
        m = masks["LEADING→WEAKENING"]
        assert int(m.to_numpy().sum()) == 1
        assert bool(m.loc[DATES[4], "AAA"])
        # Continuation pair counts the stays.
        m = masks["LEADING→LEADING"]
        assert int(m["AAA"].sum()) == 2  # weeks 3 and 4

    def test_nan_prev_produces_no_transition(self):
        quad = _frame("LEADING")
        quad_p = _frame(None)
        frames = make_frames(quadrant=quad, quadrant_prev=quad_p)
        masks = rs.build_event_masks(frames)["transitions"]
        total = sum(int(m.to_numpy().sum()) for m in masks.values())
        assert total == 0


class TestCrosses:
    def test_ratio_cross_up_and_down(self):
        ratio = _num_frame(101.0)
        ratio_p = _num_frame(101.0)
        ratio.loc[DATES[2], "AAA"] = 100.5
        ratio_p.loc[DATES[2], "AAA"] = 99.4   # cross up at week 3
        ratio.loc[DATES[4], "BBB"] = 98.0
        ratio_p.loc[DATES[4], "BBB"] = 100.2  # cross down at week 5
        frames = make_frames(ratio=ratio, ratio_prev=ratio_p)
        masks = rs.build_event_masks(frames)["ratio_cross"]

        up = masks["rs_ratio ↑100 (prev<100 → ≥100)"]
        dn = masks["rs_ratio ↓100 (prev≥100 → <100)"]
        assert int(up.to_numpy().sum()) == 1
        assert bool(up.loc[DATES[2], "AAA"])
        assert int(dn.to_numpy().sum()) == 1
        assert bool(dn.loc[DATES[4], "BBB"])

    def test_momentum_alt_entry_requires_ratio_ge100(self):
        momo = _num_frame(101.0)
        momo_p = _num_frame(99.0)   # everyone crosses up everywhere
        ratio = _num_frame(99.0)    # nobody >= 100
        ratio.loc[DATES[1], "AAA"] = 101.0
        frames = make_frames(momo=momo, momo_prev=momo_p, ratio=ratio)
        masks = rs.build_event_masks(frames)["momentum_cross"]

        alt = masks["momentum ↑100 while ratio≥100 (alt entry)"]
        assert int(alt.to_numpy().sum()) == 1
        assert bool(alt.loc[DATES[1], "AAA"])


class TestHeadingFlips:
    def test_flip_only_on_change_with_valid_prev(self):
        heading = _frame("NE")
        heading["AAA"] = ["NE", "NE", "SW", "SW", "NE", "NE"]
        frames = make_frames(heading=heading)
        masks = rs.build_event_masks(frames)["heading_flip"]

        to_ne = masks["heading → NE (↗)"]
        to_sw = masks["heading → SW (↙)"]
        # AAA flips SW at week3 and NE at week5; BBB never flips
        # (week1 has no prev, so the first NE is an appearance).
        assert int(to_ne["AAA"].sum()) == 1
        assert bool(to_ne.loc[DATES[4], "AAA"])
        assert int(to_ne["BBB"].sum()) == 0
        assert int(to_sw["AAA"].sum()) == 1
        assert bool(to_sw.loc[DATES[2], "AAA"])


class TestStates:
    def test_residence_counts_quadrant_weeks(self):
        quad = _frame("LEADING")
        quad["BBB"] = ["LAGGING"] * 3 + ["LEADING"] * 3
        frames = make_frames(quadrant=quad)
        res = rs.build_event_masks(frames)["residence"]
        assert int(res["LEADING"].to_numpy().sum()) == 9
        assert int(res["LAGGING"].to_numpy().sum()) == 3
        assert int(res["IMPROVING"].to_numpy().sum()) == 0

    def test_vel_dir_gated_on_finite_velocity(self):
        vel_dir = _frame("DECELERATING")
        velocity = _num_frame(np.nan)  # NaN vel must not count
        frames = make_frames(vel_dir=vel_dir, velocity=velocity)
        masks = rs.build_event_masks(frames)["vel_dir"]
        assert int(masks["DECELERATING"].to_numpy().sum()) == 0

    def test_lead_w_buckets(self):
        quad = _frame("LEADING")
        lead_w = _num_frame(1.0)
        lead_w["BBB"] = [1, 2, 3, 5, 8, 12]
        frames = make_frames(quadrant=quad, lead_w=lead_w)
        masks = rs.build_event_masks(frames)["lead_buckets"]
        assert int(masks["LEADING, lead_w 1–2"]["BBB"].sum()) == 2
        assert int(masks["LEADING, lead_w 3–6"]["BBB"].sum()) == 2
        assert int(masks["LEADING, lead_w 7+"]["BBB"].sum()) == 2


# ------------------------------------------------------------------
# Forward returns / horizon masking
# ------------------------------------------------------------------


class TestForwardReturns:
    def _pivot(self):
        return make_pivot({
            "SPY": [100, 101, 102, 103, 104, 105],
            "AAA": [100, 102, 104, 106, 108, 110],
            "BBB": [100, 100, 100, 100, 100, 100],
        })

    def test_shift_math(self):
        fwd = rs.forward_return_frames(self._pivot(), "SPY")
        ret, exc = fwd[1]
        # AAA 1w: 102/100 - 1 = 2%; SPY 1%; excess = 1%.
        assert ret.loc[DATES[0], "AAA"] == pytest.approx(0.02)
        assert exc.loc[DATES[0], "AAA"] == pytest.approx(0.01)
        # BBB flat vs SPY +1% → excess -1%.
        assert exc.loc[DATES[0], "BBB"] == pytest.approx(-0.01)

    def test_horizon_masking_at_series_end(self):
        fwd = rs.forward_return_frames(self._pivot(), "SPY")
        ret1, _ = fwd[1]
        ret4, _ = fwd[4]
        ret13, _ = fwd[13]
        assert ret1.iloc[-1].isna().all()
        assert ret1.iloc[-2].notna().all()
        assert ret4.iloc[-4:].isna().all().all()
        assert ret4.iloc[-5].notna().all()
        assert ret13.isna().all().all()  # h=13 > whole tiny series

    def test_excess_uses_same_h_for_benchmark(self):
        fwd = rs.forward_return_frames(self._pivot(), "SPY")
        ret4, exc4 = fwd[4]
        # AAA 4w: 108/100-1 = 8%; SPY 4w: 104/100-1 = 4% → exc 4%.
        assert ret4.loc[DATES[0], "AAA"] == pytest.approx(0.08)
        assert exc4.loc[DATES[0], "AAA"] == pytest.approx(0.04)


# ------------------------------------------------------------------
# summarize / baseline
# ------------------------------------------------------------------


class TestSummarize:
    def test_stats_math(self):
        mask = pd.DataFrame(True, index=DATES[:3], columns=TICKERS)
        nan3 = [np.nan] * 3
        ret = pd.DataFrame(
            {"AAA": [0.02, -0.01, 0.03] + nan3,
             "BBB": [0.00, 0.01, -0.02] + nan3},
            index=DATES)
        exc = ret.copy()
        s = rs.summarize(mask, ret, exc)
        vals = np.array([0.02, 0.00, -0.01, 0.01, 0.03, -0.02])
        assert s["n"] == 6
        assert s["exc_mean"] == pytest.approx(vals.mean())
        assert s["exc_med"] == pytest.approx(np.median(vals))
        assert s["hit"] == pytest.approx((vals > 0).mean())
        assert s["t"] == pytest.approx(
            vals.mean() / (vals.std(ddof=1) / math.sqrt(6)))

    def test_nan_events_are_skipped(self):
        # Events in the last row have NaN forward returns → dropped.
        mask = pd.DataFrame(True, index=DATES, columns=TICKERS)
        pivot = make_pivot({"SPY": [100]*6, "AAA": [100]*6,
                            "BBB": [100]*6})
        _, exc = rs.forward_return_frames(pivot, "SPY")[1]
        ret = exc  # flat world: ret == exc == 0 where defined
        s = rs.summarize(mask, ret, exc)
        assert s["n"] == 10  # 12 cells minus 2 in the last week

    def test_empty_mask(self):
        mask = pd.DataFrame(False, index=DATES, columns=TICKERS)
        ret = pd.DataFrame(0.01, index=DATES, columns=TICKERS)
        s = rs.summarize(mask, ret, ret)
        assert s["n"] == 0
        assert np.isnan(s["t"])


class TestClusterRobustStats:
    def test_weekly_differential_series_cross_sectional_math(self):
        exc = pd.DataFrame(
            {"AAA": [0.01, 0.02, np.nan],
             "BBB": [0.03, 0.04, 0.05]},
            index=DATES[:3])
        mask = pd.DataFrame(
            {"AAA": [True, True, True],
             "BBB": [False, False, False]}, index=DATES[:3])
        base = pd.DataFrame(True, index=DATES[:3], columns=TICKERS)
        x = rs.weekly_differential_series(mask, base, exc)
        # Week 1: signal mean .01 - pool mean .02 = -.01.
        # Week 2: .02 - .03 = -.01. Week 3 has no finite signal return.
        assert len(x) == 2
        assert x.iloc[0] == pytest.approx(-0.01)
        assert x.iloc[1] == pytest.approx(-0.01)

    def test_newey_west_synthetic_series_exact_values(self):
        x = np.array([0.01, 0.02, 0.03, 0.02,
                      0.01, 0.02, 0.03, 0.02])
        out = rs.newey_west_mean_t(x, lag=2)
        assert out["n_weeks"] == 8
        assert out["mean"] == pytest.approx(0.02)
        assert out["naive_t"] == pytest.approx(7.4833147735478835)
        # Bartlett long-run variance for this repeating series is
        # gamma0/2 at lag 2, hence t = 8*sqrt(2).
        assert out["lrv"] == pytest.approx(0.000025)
        assert out["nw_t"] == pytest.approx(11.313708498984761)

    def test_gap_aware_newey_west_exact_calendar_sparse_series(self):
        # Observations at calendar positions 0/1/3/6.  Exact-calendar lag 1
        # uses only pair (0,1); lag 2 only pair (1,2); lag 3 has two pairs.
        # Compressing those same observations into contiguous time would
        # use different, nearer pairs and overstates the statistic here.
        cal = pd.date_range("2024-01-05", periods=8, freq="7D")
        idx = cal[[0, 1, 3, 6]]
        x = pd.Series([1.0, 1.0, 2.0, 2.0], index=idx)
        out = rs.gap_aware_newey_west_mean_t(x, cal, lag=3)
        assert out["n_weeks"] == 4
        assert out["mean"] == pytest.approx(1.5)
        assert out["pair_lrv"] == pytest.approx(0.375)
        assert out["conservative_lrv"] == pytest.approx(0.28125)
        assert out["pair_nw_t"] == pytest.approx(4.898979485566357)
        assert out["conservative_nw_t"] == pytest.approx(5.656854249492381)
        contiguous = rs.newey_west_mean_t(x, lag=3)
        assert contiguous["nw_t"] == pytest.approx(6.92820323027551)
        assert out["pair_nw_t"] != pytest.approx(contiguous["nw_t"])

    def test_paired_thrust_drift_contrast_cancels_baseline(self):
        idx = DATES[:4]
        exc = pd.DataFrame(
            {"AAA": [0.05, 0.03, 0.04, 0.04],
             "BBB": [0.01, 0.02, 0.02, 0.02],
             "CCC": [0.00, 0.00, 0.00, 0.00]},
            index=idx)
        cols = exc.columns
        high = pd.DataFrame(False, index=idx, columns=cols)
        low = pd.DataFrame(False, index=idx, columns=cols)
        base = pd.DataFrame(True, index=idx, columns=cols)
        high["AAA"] = True
        low.loc[[idx[0], idx[3]], "BBB"] = True
        out = rs.paired_differential_contrast(
            high, low, base, exc, horizon=1, calendar_index=idx)
        # Only weeks 1 and 4 have both masks.  Within each week the common
        # baseline mean cancels exactly, leaving AAA-BBB: .04 and .02.
        assert out["shared_weeks"] == 2
        assert list(out["series"].index) == [idx[0], idx[3]]
        assert out["series"].iloc[0] == pytest.approx(0.04)
        assert out["series"].iloc[1] == pytest.approx(0.02)
        assert out["mean"] == pytest.approx(0.03)
        assert out["coverage"] == pytest.approx(0.5)
        assert "pair_nw_t" in out and "conservative_nw_t" in out

    def test_dir_label_uses_baseline_differential_not_raw_t(self):
        base = {"n": 100, "exc_mean": 0.0, "exc_std": 0.01}
        s = {"n": 100, "exc_mean": -0.01, "exc_std": 0.01,
             "t": -5.0,
             "cluster": {"mean": 0.001, "naive_t": 1.0,
                         "nw_t": 0.8, "lag": 4}}
        assert rs._dir_label(s, 0.001) == "LONG-lean"
        assert rs._dir_label(s, -0.001) == "SHORT-lean"
        assert rs._dir_label(s, 0.0) == "flat"
        # A strongly negative raw-vs-SPY t must not override a positive
        # baseline-adjusted differential.
        assert rs._dir_label(s, 0.001) == "LONG-lean"
        assert base["n"] == 100  # baseline is not needed for the label

    def test_edge_word_reserves_edge_for_nw_multiple_testing_bar(self):
        s = {"n": 100, "exc_mean": 0.01, "exc_std": 0.01,
             "cluster": {"mean": 0.002, "naive_t": 4.5,
                         "nw_t": 2.3, "lag": 13}}
        b = {"n": 1000, "exc_mean": 0.0, "exc_std": 0.01}
        words = rs._edge_word(s, b)
        assert "inconclusive-but-positive" in words
        assert "LONG edge" not in words
        s["cluster"]["nw_t"] = rs.EDGE_T_BAR + 0.1
        assert "LONG edge" in rs._edge_word(s, b)

    def test_moderate_negative_is_not_called_short_edge(self):
        s = {"n": 100, "exc_mean": -0.01, "exc_std": 0.01,
             "cluster": {"mean": -0.002, "naive_t": -4.0,
                         "nw_t": -2.2, "lag": 4}}
        b = {"n": 1000, "exc_mean": 0.0, "exc_std": 0.01}
        words = rs._edge_word(s, b)
        assert "mild negative differential" in words
        assert "not harvestable after costs" in words
        assert "SHORT edge" not in words

    def test_sparse_contiguous_significance_is_fragile_candidate_not_edge(self):
        s = {"n": 112, "exc_mean": -0.05, "exc_std": 0.01,
             "cluster": {"mean": -0.0585, "naive_t": -3.5,
                         "nw_t": -3.39, "lag": 13,
                         "pair_nw_t": -1.91,
                         "conservative_nw_t": -2.92,
                         "n_weeks": 83, "calendar_weeks": 774,
                         "coverage": 83 / 774}}
        b = {"n": 1000, "exc_mean": 0.0, "exc_std": 0.01}
        words = rs._composite_edge_word(s, b, rs.COMPOSITE_EDGE_T_BAR)
        assert "large negative candidate" in words
        assert "fragile/inconclusive sparse-event inference" in words
        assert "SHORT edge" not in words
        assert "-1.91" in words and "-2.92" in words


class TestRunStudy:
    def test_structure_and_baseline(self):
        frames = make_frames()
        spy = np.arange(100, 106, dtype=float)
        pivot = make_pivot({"SPY": spy, "AAA": spy, "BBB": 2.0 * spy})
        fwd = rs.forward_return_frames(pivot, "SPY", horizons=(1,))
        study = rs.run_study(frames, fwd)
        assert set(study["families"]) == {
            "transitions", "ratio_cross", "momentum_cross",
            "heading_flip", "residence", "vel_dir", "lead_buckets"}
        b = study["baseline"][1]
        # 12 ticker-weeks, last week masked out → 10.
        assert b["n"] == 10
        # Both tickers move 1:1 with SPY → every excess exactly 0.
        assert b["exc_mean"] == pytest.approx(0.0, abs=1e-12)
        res = study["families"]["residence"]["LEADING"][1]
        assert res["n"] == 10
        assert res["hit"] == pytest.approx(0.0)  # 0 excess is not >0
        assert "cluster" in res
        assert res["cluster"]["lag"] == 1
        assert res["cluster"]["n_weeks"] > 0


# ------------------------------------------------------------------
# RRG-EDGE-T2 composite masks
# ------------------------------------------------------------------


def make_composite_frames() -> dict:
    """Synthetic LAGGING→IMPROVING events with controlled velocities.

    Event-week velocities at LAGGING→IMPROVING events are exactly
    [1, 2, 3, 4]: AAA at weeks 2/4/6 has 1/2/3 and heading NE, while BBB
    at week 2 has 4 but heading SW.  Non-event cells are deliberately 99
    so the tests prove that only event-week velocities enter the pooled
    quantile distribution.
    """
    quad = _frame("IMPROVING")
    quad["AAA"] = ["LAGGING", "IMPROVING", "LAGGING", "IMPROVING",
                   "LAGGING", "IMPROVING"]
    quad["BBB"] = ["LAGGING", "IMPROVING", "IMPROVING", "IMPROVING",
                   "IMPROVING", "IMPROVING"]
    velocity = _num_frame(99.0)
    velocity.loc[DATES[1], "AAA"] = 1.0
    velocity.loc[DATES[3], "AAA"] = 2.0
    velocity.loc[DATES[5], "AAA"] = 3.0
    velocity.loc[DATES[1], "BBB"] = 4.0
    heading = _frame("NE")
    heading.loc[DATES[1], "BBB"] = "SW"
    return make_frames(quadrant=quad, quadrant_prev=quad.shift(1),
                       velocity=velocity, heading=heading)


class TestCompositeMasks:
    def test_pooled_velocity_quantiles_use_only_transition_events(self):
        fams, meta = rs.build_composite_event_masks(make_composite_frames())
        qs = meta["LAGGING→IMPROVING"]["pooled_quantiles"]
        assert meta["LAGGING→IMPROVING"]["transition_events"] == 4
        assert meta["LAGGING→IMPROVING"]["velocity_events"] == 4
        # Exact linear-interpolated quantiles of [1, 2, 3, 4]; the 99s
        # in non-event weeks must not contaminate the distribution.
        assert qs[0.5] == pytest.approx(2.5)
        assert qs[0.75] == pytest.approx(3.25)
        assert qs[0.9] == pytest.approx(3.7)
        assert qs[1.0 / 3.0] == pytest.approx(2.0)
        assert qs[2.0 / 3.0] == pytest.approx(3.0)
        assert "LAGGING→IMPROVING headline composites" in fams

    def test_ne_heading_conjunction_excludes_sw_high_velocity_event(self):
        fams, _ = rs.build_composite_event_masks(make_composite_frames())
        head = fams["LAGGING→IMPROVING headline composites"]
        top50 = head[
            "LAGGING→IMPROVING × NE × velocity top-50% pooled"]
        # Pooled top-50% raw velocities are 3 and 4, but the velocity=4
        # event is SW; only AAA's velocity=3 NE event survives.
        assert int(top50.to_numpy().sum()) == 1
        assert bool(top50.loc[DATES[5], "AAA"])
        assert not bool(top50.loc[DATES[1], "BBB"])
        top10 = head[
            "LAGGING→IMPROVING × NE × velocity top-10% pooled"]
        assert int(top10.to_numpy().sum()) == 0

    def test_negative_control_and_attribution_masks(self):
        fams, _ = rs.build_composite_event_masks(make_composite_frames())
        decomp = fams["LAGGING→IMPROVING velocity decomposition"]
        neg = decomp[
            "LAGGING→IMPROVING × NE × velocity bottom-50% pooled "
            "(negative control)"]
        # Below the pooled median 2.5, NE-only: AAA velocities 1 and 2.
        assert int(neg.to_numpy().sum()) == 2
        assert bool(neg.loc[DATES[1], "AAA"])
        assert bool(neg.loc[DATES[3], "AAA"])
        ne_only = decomp["LAGGING→IMPROVING × NE (no velocity filter)"]
        vel_only = decomp[
            "LAGGING→IMPROVING × velocity top-50% pooled "
            "(no heading filter)"]
        assert int(ne_only.to_numpy().sum()) == 3
        assert int(vel_only.to_numpy().sum()) == 2  # includes the SW v=4 event

    def test_velocity_tercile_split_all_headings(self):
        fams, _ = rs.build_composite_event_masks(make_composite_frames())
        decomp = fams["LAGGING→IMPROVING velocity decomposition"]
        low = decomp[
            "LAGGING→IMPROVING velocity tercile low (all headings)"]
        mid = decomp[
            "LAGGING→IMPROVING velocity tercile mid (all headings)"]
        high = decomp[
            "LAGGING→IMPROVING velocity tercile high (all headings)"]
        # q33/q67 of [1,2,3,4] are exactly 2/3 with linear interpolation:
        # low <2 => {1}; 2<=mid<3 => {2}; high >=3 => {3,4}.
        assert int(low.to_numpy().sum()) == 1
        assert int(mid.to_numpy().sum()) == 1
        assert int(high.to_numpy().sum()) == 2

    def test_composite_study_structure_uses_all_three_families(self):
        frames = make_composite_frames()
        spy = np.arange(100, 106, dtype=float)
        pivot = make_pivot({"SPY": spy, "AAA": spy, "BBB": 2.0 * spy})
        fwd = rs.forward_return_frames(pivot, "SPY", horizons=(1,))
        study = rs.run_composite_study(frames, fwd)
        assert set(study["families"]) == {
            "LAGGING→IMPROVING headline composites",
            "IMPROVING→LEADING golden-cross controls",
            "LAGGING→IMPROVING velocity decomposition"}
        total_masks = sum(len(v) for v in study["families"].values())
        assert total_masks == 15
        assert "pooled_quantiles" in study["meta"]["LAGGING→IMPROVING"]
        assert set(study["direct_contrasts"]) == {
            "top-50%", "top-25%", "top-10%"}
        assert "coverage" in study["direct_contrasts"]["top-50%"][1]

    def test_decision_row_does_not_hide_significant_negative_control(self):
        def stat(nw, mean):
            return {"n": 150, "exc_mean": mean, "exc_std": 0.01,
                    "cluster": {"mean": mean, "naive_t": nw,
                                "nw_t": nw, "lag": 1, "n_weeks": 100}}
        hs = {1: stat(0.5, 0.001), 4: stat(-1.0, -0.001),
              13: stat(-3.4, -0.004)}
        baseline = {h: {"n": 1000, "exc_mean": 0.0, "exc_std": 0.01}
                    for h in hs}
        row = rs._decision_row(hs, baseline)
        assert row["h"] == 13
        words = rs._edge_word(row["s"], baseline[13],
                              rs.COMPOSITE_EDGE_T_BAR)
        assert "SHORT edge" in words


# ------------------------------------------------------------------
# RRG-EDGE-T3 fade masks
# ------------------------------------------------------------------


def make_fade_frames() -> dict:
    """Synthetic state grid with exact level/heading/persistence cells."""
    ratio = _num_frame(100.0)
    ratio["AAA"] = [100.5, 102.5, 105.5, 110.5, 99.5, 96.5]
    ratio["BBB"] = [94.5, 89.5, 105.5, 94.5, 101.0, 90.0]
    heading = _frame("NE")
    heading["AAA"] = ["NE", "SE", "SW", "NW", "SE", "SW"]
    heading["BBB"] = ["SW", "NE", "SW", "NW", "NE", "NE"]
    lead_w = _num_frame(8.0)
    lag_w = _num_frame(1.0)
    lag_w["AAA"] = [1, 2, 3, 6, 7, 12]
    quad = _frame("LEADING")
    quad["AAA"] = ["LAGGING"] * 6
    return make_frames(ratio=ratio, heading=heading, lead_w=lead_w,
                       lag_w=lag_w, quadrant=quad)


class TestFadeMasks:
    def test_rs_ratio_level_buckets_upper_and_lower(self):
        fams = rs.build_fade_event_masks(make_fade_frames())
        upper = fams["rs_ratio upper stretch levels"]
        lower = fams["rs_ratio lower mirror levels"]
        assert int(upper["rs_ratio 100–102 (mild stretch)"]
                   .to_numpy().sum()) == 2  # AAA 100.5 + BBB 101.0
        assert int(upper["rs_ratio 102–105 (moderate stretch)"]
                   .to_numpy().sum()) == 1
        assert int(upper["rs_ratio 105–110 (large stretch)"]
                   .to_numpy().sum()) == 2
        assert int(upper["rs_ratio ≥110 (extreme stretch)"]
                   .to_numpy().sum()) == 1
        assert bool(upper["rs_ratio ≥110 (extreme stretch)"]
                    .loc[DATES[3], "AAA"])
        assert int(lower["rs_ratio 98–100 (mild discount)"]
                   .to_numpy().sum()) == 1
        assert int(lower["rs_ratio 95–98 (moderate discount)"]
                   .to_numpy().sum()) == 1
        assert int(lower["rs_ratio 90–95 (large discount)"]
                   .to_numpy().sum()) == 2
        assert int(lower["rs_ratio ≤90 (extreme discount)"]
                   .to_numpy().sum()) == 2  # includes exact 90.0 tail
        assert bool(lower["rs_ratio ≤90 (extreme discount)"]
                    .loc[DATES[5], "BBB"])

    def test_lead7_heading_composites_are_not_current_quadrant_gated(self):
        fams = rs.build_fade_event_masks(make_fade_frames())
        rolling = fams["lead_w 7+ rolling-over composites"]
        ne = rolling["lead_w 7+ × heading NE (persistent extended leader)"]
        se = rolling["lead_w 7+ × heading SE (extended, momentum slipping)"]
        sw = rolling["lead_w 7+ × heading SW (extended rollover)"]
        nw = rolling["lead_w 7+ × heading NW (extended weakening)"]
        both = rolling[
            "lead_w 7+ × heading SE/SW (exact rollover hypothesis)"]
        assert int(ne.to_numpy().sum()) == 4
        assert int(se.to_numpy().sum()) == 2
        assert int(sw.to_numpy().sum()) == 4
        assert int(nw.to_numpy().sum()) == 2
        assert int(both.to_numpy().sum()) == 6
        # AAA is LAGGING in every synthetic week; the lead_w composite still
        # fires because recent LEADING residence + rollover heading is the
        # pre-registered state, independent of current quadrant.
        assert bool(sw.loc[DATES[2], "AAA"])

    def test_lag_w_mirror_buckets_require_current_lagging(self):
        fams = rs.build_fade_event_masks(make_fade_frames())
        lag = fams["lag_w mirror buckets"]
        assert int(lag["LAGGING, lag_w 1–2"].to_numpy().sum()) == 2
        assert int(lag["LAGGING, lag_w 3–6"].to_numpy().sum()) == 2
        assert int(lag["LAGGING, lag_w 7+"].to_numpy().sum()) == 2
        # BBB has lag_w=1 but remains LEADING, so it contributes nothing.
        assert int(lag["LAGGING, lag_w 1–2"]["BBB"].sum()) == 0

    def test_stretch_rollover_and_oversold_turnup_masks(self):
        fams = rs.build_fade_event_masks(make_fade_frames())
        stretch = fams["stretch × rollover composites"]
        short = stretch["rs_ratio ≥105 × heading SW (stretch rollover)"]
        long = stretch["rs_ratio ≤95 × heading NE (oversold turn-up)"]
        assert int(short.to_numpy().sum()) == 2
        assert bool(short.loc[DATES[2], "AAA"])  # 105.5 + SW
        assert bool(short.loc[DATES[2], "BBB"])  # 105.5 + SW
        assert not bool(short.loc[DATES[3], "AAA"])  # 110.5 but NW
        assert int(long.to_numpy().sum()) == 2
        assert bool(long.loc[DATES[1], "BBB"])  # 89.5 + NE
        assert bool(long.loc[DATES[5], "BBB"])  # exact 90.0 tail + NE
        assert not bool(long.loc[DATES[3], "BBB"])  # 94.5 but NW

    def test_fade_study_structure_and_direct_contrasts(self):
        frames = make_fade_frames()
        spy = np.arange(100, 106, dtype=float)
        pivot = make_pivot({"SPY": spy, "AAA": spy, "BBB": 2.0 * spy})
        fwd = rs.forward_return_frames(pivot, "SPY", horizons=(1,))
        study = rs.run_fade_study(frames, fwd)
        assert set(study["families"]) == {
            "rs_ratio upper stretch levels",
            "rs_ratio lower mirror levels",
            "lead_w 7+ rolling-over composites",
            "lag_w mirror buckets",
            "stretch × rollover composites"}
        total_masks = sum(len(v) for v in study["families"].values())
        assert total_masks == 18
        assert set(study["direct_contrasts"]) == {
            "extreme upper stretch minus mild upper stretch",
            "extreme lower discount minus mild lower discount",
            "lead7 SE/SW rollover minus lead7 NE persistence",
            "lead7 SW minus lead7 NE",
            "stretch SW minus stretch not-SW",
            "oversold NE minus oversold not-NE"}
        assert "coverage" in study["direct_contrasts"][
            "lead7 SW minus lead7 NE"][1]
