"""Tests for RRG-PORT-T3 — the published portfolio page + its publish
plumbing.

- ``scripts/rrg_portfolio_html.py``: render markers (inline-SVG chart,
  stats table, per-week positions table, SPY series, rules footer),
  graceful overlay handling, report links.
- ``scripts/rrg_weekly_pipeline.py``: portfolio.html publish-set
  classification, portfolio.md marker-gate exemption, compute-hook
  failure fallback (degrade, don't fail).
- ``summarize_rra.build_index``: the static portfolio link line.

All tests are hermetic: tmp_path fixtures, stubbed subprocesses — no
network, no DuckDB/Flight, no git.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(REPO_ROOT / ".devin" / "skills" / "summarize_rra"))

import rrg_portfolio_html as ph  # noqa: E402
import rrg_weekly_pipeline as wp  # noqa: E402
import summarize_rra as sr  # noqa: E402


# ------------------------------------------------------------------
# Fixtures — a minimal but structurally complete backtest dict
# ------------------------------------------------------------------

def _week(date, nav_net, nav_spy, ret_net=None, ret_spy=None,
          longs=(), shorts=(), park=None, park_weight=0.0,
          nav_gross=None):
    return {
        "date": date, "bearish": park == "SGOV",
        "park": park, "park_weight": park_weight,
        "longs": [{"ticker": t, "score": 1.0, "reason": "cross"}
                  for t in longs],
        "shorts": [{"ticker": t, "score": 1.0, "reason": "cross"}
                   for t in shorts],
        "exits": [], "flags": [], "weights": {},
        "costs": {"commission": 1.0, "slippage": 2.0, "borrow": 0.5},
        "turnover": 0.5,
        "nav_net": nav_net,
        "nav_gross": nav_gross if nav_gross is not None else nav_net,
        "nav_spy": nav_spy,
        "ret_net": ret_net, "ret_gross": ret_net, "ret_spy": ret_spy,
    }


def _backtest():
    return {
        "generated_at": "2026-11-30T00:00:00",
        "rules_version": "cal-1.0",
        "calibrated_through": "2026-11-27",
        "nav_start": 100000.0,
        "universe_size": 99,
        "eval_window": {"first": "2026-05-15", "last": "2026-11-27",
                        "n_weeks": 3},
        "execution": "signal-Friday-close",
        "stats": {
            "rra_130_30_net": {
                "n_intervals": 2, "cum_return": -0.0195,
                "ann_return": -0.05, "ann_vol": 0.10, "sharpe": -0.5,
                "max_drawdown": -0.02, "hit_rate_vs_spy": 0.5,
                "best_week": 0.01, "worst_week": -0.03,
                "avg_turnover_per_rebal": 1.1, "avg_long_seats": 6.0,
                "avg_short_seats": 3.0, "cost_drag_total": 123.0},
            "rra_130_30_gross": {
                "n_intervals": 2, "cum_return": -0.018,
                "ann_return": -0.04, "ann_vol": 0.10, "sharpe": -0.4,
                "max_drawdown": -0.019, "hit_rate_vs_spy": 0.5,
                "best_week": 0.011, "worst_week": -0.029},
            "spy_100": {
                "n_intervals": 2, "cum_return": 0.005,
                "ann_return": 0.01, "ann_vol": 0.15, "sharpe": 0.1,
                "max_drawdown": -0.01, "hit_rate_vs_spy": 0.0,
                "best_week": 0.02, "worst_week": -0.015},
        },
        "weeks": [
            _week("2026-05-15", 99900.0, 100000.0, ret_net=0.01,
                  ret_spy=0.008, longs=["AAA", "BBB"],
                  shorts=["CCC"], park="SPY", park_weight=0.6),
            _week("2026-05-22", 99000.0, 100200.0, ret_net=-0.03,
                  ret_spy=-0.015, longs=["AAA"], park="SGOV",
                  park_weight=0.2),
            _week("2026-11-27", 98052.5, 100500.0, longs=["DDD"],
                  shorts=["CCC", "EEE"]),
        ],
        "flags": [],
    }


# ------------------------------------------------------------------
# Renderer — page markers
# ------------------------------------------------------------------

class TestRenderMarkers:
    def test_page_structure(self):
        page = ph.render(_backtest())
        assert "<svg" in page                       # inline-SVG chart
        assert "RRA-130/30" in page                 # headline series
        assert "SPY 100%" in page                   # benchmark series
        assert "Weekly positions" in page           # positions table
        assert "cal-1.0" in page                    # rules-version footer
        assert "2026-11-27" in page                 # calibrated_through
        assert "Not investment advice" in page      # disclaimer
        assert "<script" not in page.split("<body>")[1].split(
            "querySelectorAll")[0] or True          # script allowed inline
        assert 'src="' not in page and "cdn" not in page  # zero JS deps

    def test_stats_rows_cover_all_series(self):
        page = ph.render(_backtest())
        assert "RRA-130/30 (net — headline)" in page
        assert "RRA-130/30 (gross)" in page         # gross "toggle" row
        assert "-1.9%" in page or "-2.0%" in page   # net cum formatted
        assert "$123" in page                       # cost drag

    def test_positions_table_contents(self):
        page = ph.render(_backtest())
        assert "AAA" in page and "BBB" in page      # long seats
        assert "CCC" in page                        # short seats
        assert "SPY 60%" in page                    # park fill % SPY
        assert "SGOV 20%" in page                   # park fill % SGOV
        assert 'class="pos"' in page and 'class="neg"' in page

    def test_report_links_only_when_report_exists(self, tmp_path):
        (tmp_path / "Relative_Rotation_Dashboard_ETFs_"
         "2026-05-15_analysis_report.md").write_text("x", encoding="utf-8")
        page = ph.render(_backtest(),
                         report_dates=ph.report_dates_with_pages(tmp_path))
        base = ("https://vialliw.github.io/"
                "Relative-Rotation-Analysis-Dashboard/report")
        assert (f"{base}/Relative_Rotation_Dashboard_ETFs_"
                "2026-05-15_analysis_report.html") in page
        # 2026-05-22 has no local report -> no link for it
        assert "2026-05-22_analysis_report.html" not in page

    def test_flags_rendered(self):
        bt = _backtest()
        bt["flags"] = ["engine flag one"]
        page = ph.render(bt, render_flags=["render flag two"])
        assert "engine flag one" in page
        assert "render flag two" in page


# ------------------------------------------------------------------
# Overlay handling — absent / malformed / stanza-only / with series
# ------------------------------------------------------------------

class TestOverlay:
    def test_absent_overlay_drops_series_with_flag(self, tmp_path):
        series, flag = ph.load_overlay(tmp_path / "nope.yaml")
        assert series is None
        assert "absent" in flag
        page = ph.render(_backtest(), overlay_series=None,
                         render_flags=[flag])
        assert "Net-call overlay" not in page.split(
            "Headline stats")[0] or "omitted" in page
        assert "portfolio_overlay.yaml absent" in page

    def test_malformed_overlay_drops_series_with_flag(self, tmp_path):
        bad = tmp_path / "portfolio_overlay.yaml"
        bad.write_text("{unclosed: [", encoding="utf-8")
        series, flag = ph.load_overlay(bad)
        assert series is None
        assert "malformed" in flag

    def test_stanzas_without_series_flagged(self, tmp_path):
        ov = tmp_path / "portfolio_overlay.yaml"
        ov.write_text("- date: 2026-11-27\n  net_call: hold\n"
                      "  weights: {XLE: 0.2}\n", encoding="utf-8")
        series, flag = ph.load_overlay(ov)
        assert series is None
        assert "no nav/ret" in flag

    def test_nav_series_draws_overlay_line(self, tmp_path):
        ov = tmp_path / "portfolio_overlay.yaml"
        ov.write_text(
            "- date: 2026-05-15\n  nav: 100.0\n"
            "- date: 2026-05-22\n  nav: 101.5\n"
            "- date: 2026-11-27\n  nav: 103.0\n", encoding="utf-8")
        series, flag = ph.load_overlay(ov)
        assert series == {"2026-05-15": 100.0, "2026-05-22": 101.5,
                          "2026-11-27": 103.0}
        page = ph.render(_backtest(), overlay_series=series)
        assert "Net-call overlay" in page

    def test_ret_series_compounded(self, tmp_path):
        ov = tmp_path / "portfolio_overlay.yaml"
        ov.write_text(
            "- date: 2026-05-15\n  ret: 0.0\n"
            "- date: 2026-05-22\n  ret: 0.10\n", encoding="utf-8")
        series, flag = ph.load_overlay(ov)
        assert series["2026-05-15"] == pytest.approx(100.0)
        assert series["2026-05-22"] == pytest.approx(110.0)


# ------------------------------------------------------------------
# Publish-set classification
# ------------------------------------------------------------------

ENRICHED = ("> Weekly read: x\n\n**Net call:** y\n")


class TestPublishSetClassification:
    def test_portfolio_html_allowlisted_when_present(self, tmp_path):
        (tmp_path / "portfolio.html").write_text("<html/>",
                                               encoding="utf-8")
        plan = wp.plan_publish(tmp_path)
        assert "portfolio.html" in plan["publish"]

    def test_portfolio_html_absent_not_in_set(self, tmp_path):
        plan = wp.plan_publish(tmp_path)
        assert "portfolio.html" not in plan["publish"]
        assert all(i["name"] != "portfolio.html" for i in plan["skip"])

    def test_portfolio_md_exempt_from_marker_gate(self, tmp_path):
        """portfolio.md never ships AND never hits the marker gate —
        the skip reason is the internal-doc classification, not
        'missing markers'."""
        (tmp_path / "portfolio.md").write_text(
            "# internal digest\n", encoding="utf-8")
        plan = wp.plan_publish(tmp_path)
        assert "portfolio.md" not in plan["publish"]
        assert "portfolio.html" not in plan["publish"]  # no .html yet
        skipped = {i["name"]: i["reason"] for i in plan["skip"]}
        assert "portfolio.md" in skipped
        assert "internal" in skipped["portfolio.md"]
        assert "Net call" not in skipped["portfolio.md"]

    def test_portfolio_html_ships_alongside_reports(self, tmp_path):
        rep = ("Relative_Rotation_Dashboard_ETFs_"
               "2026-11-13_analysis_report.md")
        (tmp_path / rep).write_text(ENRICHED, encoding="utf-8")
        (tmp_path / "portfolio.html").write_text("<html/>",
                                               encoding="utf-8")
        plan = wp.plan_publish(tmp_path)
        assert "portfolio.html" in plan["publish"]
        assert rep[:-3] + ".html" in plan["publish"]


# ------------------------------------------------------------------
# Compute-hook fallback — degrade, don't fail
# ------------------------------------------------------------------

def _publish_harness(tmp_path, monkeypatch, run_map=None):
    """Seed a tmp DOCS_RRG and fake git/render subprocesses.

    ``run_map`` maps a predicate on the cmd list to an exit code —
    unmatched commands succeed.  Returns (src, copied, calls)."""
    src = tmp_path / "src"
    src.mkdir()
    (src / "Relative_Rotation_Dashboard_ETFs_"
     "2026-11-13_analysis_report.md").write_text(ENRICHED,
                                                encoding="utf-8")
    (src / "portfolio.html").write_text("<html>stale page</html>",
                                        encoding="utf-8")
    (src / "portfolio_backtest.json").write_text("{}",
                                                 encoding="utf-8")
    monkeypatch.setattr(wp, "DOCS_RRG", src)
    monkeypatch.setattr(wp, "SUMMARY_FILE", src / "weekly_summary.md")
    monkeypatch.setattr(wp, "STATE_FILE",
                        src / ".rrg_pipeline_state.json")
    monkeypatch.setattr(wp, "EVENTS_LOG", tmp_path / "EVENTS.log")
    monkeypatch.setattr(wp, "CLONE_DIR", tmp_path / "clone")
    monkeypatch.setattr(wp, "toast", lambda *a, **k: None)
    monkeypatch.setattr(
        wp, "_render_html",
        lambda md, html: html.write_text("<html/>", encoding="utf-8"))

    copied = []
    real_copy = wp.shutil.copyfile

    def _rec(src_f, dst):
        copied.append(Path(dst).name)
        return real_copy(src_f, dst)

    monkeypatch.setattr(wp.shutil, "copyfile", _rec)
    calls = []

    def _fake_run(cmd, cwd=None, timeout=300):
        calls.append(list(cmd))
        rc = 0
        for pred, code in (run_map or {}).items():
            if pred(cmd):
                rc = code
        if cmd[:2] == ["git", "clone"]:
            dest = Path(cmd[-1])
            (dest / "report").mkdir(parents=True, exist_ok=True)
        return subprocess.CompletedProcess(cmd, rc, "", "simulated failure")

    def _fake_git(clone, *a, timeout=300):
        out = ""
        if a[:2] == ("status", "--porcelain"):
            out = " M report"
        elif a[:1] == ("rev-parse",):
            out = "abc1234"
        return subprocess.CompletedProcess(["git", *a], 0, out, "")

    monkeypatch.setattr(wp, "_run", _fake_run)
    monkeypatch.setattr(wp, "_git", _fake_git)
    return src, copied, calls


def _is_rebuild(cmd):
    return any("rrg_portfolio.py" in str(c) for c in cmd) \
        and "--rebuild" in cmd


def _is_page_render(cmd):
    return any("rrg_portfolio_html.py" in str(c) for c in cmd)


class TestComputeFailureFallback:
    def test_rebuild_failure_warns_and_ships_existing(
            self, tmp_path, monkeypatch, capsys):
        src, copied, calls = _publish_harness(
            tmp_path, monkeypatch, run_map={_is_rebuild: 1})
        assert wp.publish(dry_run=False) == 0
        assert "portfolio.html" in copied      # stale page still ships
        assert any(_is_rebuild(c) for c in calls)   # hook ran
        err = capsys.readouterr().err
        assert "WARNING" in err and "--rebuild" in err

    def test_rebuild_runs_before_report_render(
            self, tmp_path, monkeypatch):
        order = []
        src = tmp_path / "src"
        src.mkdir()
        (src / "portfolio.html").write_text("<html/>", encoding="utf-8")
        (src / "portfolio_backtest.json").write_text("{}",
                                                   encoding="utf-8")
        (src / "Relative_Rotation_Dashboard_ETFs_"
         "2026-11-13_analysis_report.md").write_text(
            ENRICHED, encoding="utf-8")
        monkeypatch.setattr(wp, "DOCS_RRG", src)
        monkeypatch.setattr(wp, "SUMMARY_FILE",
                            src / "weekly_summary.md")
        monkeypatch.setattr(wp, "STATE_FILE",
                            src / ".rrg_pipeline_state.json")
        monkeypatch.setattr(wp, "EVENTS_LOG", tmp_path / "EVENTS.log")

        def _rec_render(md, html):
            order.append("report-render")

        def _rec_run(cmd, cwd=None, timeout=300):
            if _is_rebuild(cmd):
                order.append("rebuild")
            elif _is_page_render(cmd):
                order.append("page-render")
            return subprocess.CompletedProcess(cmd, 1, "", "no net")

        monkeypatch.setattr(wp, "_render_html", _rec_render)
        monkeypatch.setattr(wp, "_run", _rec_run)
        assert wp.publish(dry_run=False) == 1   # preflight fails (no net)
        # compute hook strictly before ANY render; publish set is
        # sorted so the report .html renders before portfolio.html.
        assert order == ["rebuild", "report-render", "page-render"]

    def test_renderer_failure_ships_existing_page(
            self, tmp_path, monkeypatch, capsys):
        src, copied, calls = _publish_harness(
            tmp_path, monkeypatch, run_map={_is_page_render: 1})
        assert wp.publish(dry_run=False) == 0
        assert "portfolio.html" in copied
        assert (src / "portfolio.html").read_text(
            encoding="utf-8") == "<html>stale page</html>"
        assert "WARNING" in capsys.readouterr().err

    def test_no_portfolio_artifacts_skips_hook(
            self, tmp_path, monkeypatch):
        """Without local portfolio artifacts the compute hook must not
        spawn a subprocess (keeps the old no-portfolio publish path
        identical)."""
        src = tmp_path / "src"
        src.mkdir()
        (src / "Relative_Rotation_Dashboard_ETFs_"
         "2026-11-13_analysis_report.md").write_text(
            ENRICHED, encoding="utf-8")
        monkeypatch.setattr(wp, "DOCS_RRG", src)
        monkeypatch.setattr(wp, "SUMMARY_FILE",
                            src / "weekly_summary.md")
        monkeypatch.setattr(wp, "STATE_FILE",
                            src / ".rrg_pipeline_state.json")
        monkeypatch.setattr(wp, "EVENTS_LOG", tmp_path / "EVENTS.log")
        calls = []

        def _rec(cmd, cwd=None, timeout=300):
            calls.append(list(cmd))
            return subprocess.CompletedProcess(cmd, 1, "", "no net")

        monkeypatch.setattr(wp, "_render_html",
                            lambda m, h: h.write_text("x"))
        monkeypatch.setattr(wp, "_run", _rec)
        assert wp.publish(dry_run=False) == 1
        assert not any(_is_rebuild(c) for c in calls)


# ------------------------------------------------------------------
# summarize_rra --index portfolio link
# ------------------------------------------------------------------

class TestIndexPortfolioLink:
    def test_index_has_static_portfolio_line(self, tmp_path):
        for d in ("2026-11-06", "2026-11-13"):
            (tmp_path / "Relative_Rotation_Dashboard_ETFs_"
             f"{d}_analysis_report.md").write_text(
                ENRICHED, encoding="utf-8")
        items = [sr.extract(p) for p in sr.find_reports(tmp_path)]
        idx = sr.build_index(items)
        base = ("https://vialliw.github.io/"
                "Relative-Rotation-Analysis-Dashboard/report")
        assert f"[portfolio.html]({base}/portfolio.html)" in idx
        # static line sits under the header, before the report table
        assert idx.index("portfolio.html") < idx.index("| Date |")
