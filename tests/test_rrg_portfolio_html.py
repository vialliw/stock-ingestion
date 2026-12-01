"""Tests for ``scripts/rrg_portfolio_html.py`` — the standalone RRA
portfolio page renderer (design v2.2, Decision 3 — Publishing).

Covers: backtest-JSON load contract (hard fail on malformed), the
per-week report-link degrade (link only when a dated report .md
exists; RRG-PORT-T7 companion pages have ~594 reportless weeks which
must render the plain date, never a dead link), the overlay degrade,
and the T7 title/lede/no-overlay companion-page CLI options.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import rrg_portfolio_html as rh  # noqa: E402


# ------------------------------------------------------------------
# Fixtures / helpers
# ------------------------------------------------------------------


def _week(i: int, date_str: str) -> dict:
    return {
        "date": date_str,
        "longs": [{"ticker": "AAA", "score": 1.5, "reason": "cross"}],
        "shorts": [{"ticker": "BBB", "score": 1.1, "reason": "cross"}],
        "park": "SPY", "park_weight": 0.5,
        "weights": {"AAA": 0.5, "SPY": 0.5, "BBB": -0.06},
        "nav_net": 100000.0 + i * 100.0,
        "nav_gross": 100000.0 + i * 110.0,
        "nav_spy": 100000.0 + i * 50.0,
        "ret_net": 0.001, "ret_gross": 0.0011, "ret_spy": 0.0005,
        "turnover": 0.5,
        "costs": {"commission": 1.0, "slippage": 5.0, "borrow": 0.2},
        "exits": [], "flags": [],
    }


def _backtest(dates) -> dict:
    weeks = [_week(i, d) for i, d in enumerate(dates)]
    return {
        "generated_at": "2026-12-05T09:00:00",
        "rules_version": "cal-2.0-candidate",
        "calibrated_through": "2026-12-04",
        "nav_start": 100000.0,
        "universe_size": 99,
        "eval_window": {"first": dates[0], "last": dates[-1],
                        "n_weeks": len(dates)},
        "execution": "signal-Friday-close",
        "stats": {
            "rra_130_30_net": {
                "n_intervals": len(dates) - 1, "cum_return": 0.67,
                "ann_return": 0.044, "ann_vol": 0.161, "sharpe": 0.481,
                "max_drawdown": -0.277, "hit_rate_vs_spy": 0.47,
                "avg_turnover_per_rebal": 0.59, "avg_long_seats": 5.2,
                "avg_short_seats": 1.8, "cost_drag_total": 34380.0,
                "best_week": 0.05, "worst_week": -0.04},
            "rra_130_30_gross": {
                "n_intervals": len(dates) - 1, "cum_return": 0.80,
                "ann_return": 0.05, "ann_vol": 0.16, "sharpe": 0.6,
                "max_drawdown": -0.25, "hit_rate_vs_spy": 0.5,
                "best_week": 0.05, "worst_week": -0.04},
            "spy_100": {
                "n_intervals": len(dates) - 1, "cum_return": 0.30,
                "ann_return": 0.03, "ann_vol": 0.12, "sharpe": 0.3,
                "max_drawdown": -0.2, "hit_rate_vs_spy": 0.5,
                "best_week": 0.04, "worst_week": -0.05},
        },
        "weeks": weeks,
        "flags": ["park_fallback:SGOV->SPY"],
    }


def _write_report_md(dirpath: Path, date_str: str) -> None:
    (dirpath / f"Relative_Rotation_Dashboard_ETFs_{date_str}"
     "_analysis_report.md").write_text("# report\n", encoding="utf-8")


# ------------------------------------------------------------------
# load_backtest / report_dates_with_pages
# ------------------------------------------------------------------


def test_load_backtest_rejects_malformed(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"no_weeks": true}', encoding="utf-8")
    with pytest.raises(ValueError, match="not a portfolio_backtest"):
        rh.load_backtest(bad)
    missing = tmp_path / "absent.json"
    with pytest.raises(OSError):
        rh.load_backtest(missing)


def test_report_dates_with_pages_scans_md_stems(tmp_path):
    _write_report_md(tmp_path, "2026-05-15")
    _write_report_md(tmp_path, "2026-05-22")
    (tmp_path / "unrelated_file.md").write_text("x", encoding="utf-8")
    (tmp_path / "Relative_Rotation_Dashboard_ETFs_2026-05-15"
     "_analysis_prompt.json").write_text("{}", encoding="utf-8")
    dates = rh.report_dates_with_pages(tmp_path)
    assert dates == frozenset({"2026-05-15", "2026-05-22"})


# ------------------------------------------------------------------
# Positions table — report-link degrade (RRG-PORT-T7)
# ------------------------------------------------------------------


def test_positions_table_links_only_when_report_exists():
    """Long-window companion: ~594 of ~623 weeks have no dated report.
    Those rows show the plain date in the Report cell — no dead link;
    the dated weeks still link out to the Pages report .html."""
    dates = ["2020-01-03", "2020-01-10", "2026-05-15"]
    bt = _backtest(dates)
    table = rh._positions_table(bt["weeks"],
                                frozenset({"2026-05-15"}))
    # exactly one linked report (the dated week)
    assert table.count("week report</a>") == 1
    assert "Relative_Rotation_Dashboard_ETFs_2026-05-15" in table
    # reportless weeks: the date shows twice — Date cell + plain-date
    # Report cell — and never inside an <a>
    for d in ("2020-01-03", "2020-01-10"):
        assert table.count(f"<td>{d}</td>") == 2
        assert f">{d}</a>" not in table


def test_positions_table_publish_weeks_all_linked():
    """The publish path (every week has a report .md) is unchanged —
    every Report cell carries the week-report link."""
    dates = ["2026-05-15", "2026-05-22", "2026-05-29"]
    bt = _backtest(dates)
    table = rh._positions_table(bt["weeks"], frozenset(dates))
    assert table.count("week report</a>") == 3
    for d in dates:
        assert table.count(f"<td>{d}</td>") == 1  # Date cell only


# ------------------------------------------------------------------
# render() — T7 title/lede/source-label hooks + degrade contract
# ------------------------------------------------------------------


def test_render_title_lede_and_source_label():
    bt = _backtest(["2020-01-03", "2020-01-10"])
    page = rh.render(
        bt, report_dates=frozenset(),
        title="RRA Portfolio — cal-2.0 Candidate (Long-Window Companion)",
        lede="Companion page — NOT the published book.",
        source_label="docs/rra/portfolio_longwindow.json")
    assert ("<title>RRA Portfolio — cal-2.0 Candidate "
            "(Long-Window Companion)</title>") in page
    assert ("<h1>RRA Portfolio — cal-2.0 Candidate "
            "(Long-Window Companion)</h1>") in page
    assert "Companion page — NOT the published book." in page
    assert "docs/rra/portfolio_longwindow.json" in page
    # the publish-pipeline clause is publish-only
    assert "weekly publish pipeline" not in page


def test_render_default_is_publish_identical():
    """Defaults keep the publish page byte-shape: standard h1/title,
    no lede blockquote, publish footer clause present."""
    bt = _backtest(["2026-05-15", "2026-05-22"])
    page = rh.render(bt, report_dates=frozenset(bt_w["date"]
                                                for bt_w in bt["weeks"]))
    assert "<h1>RRA Portfolio — 130/30 RRG Rules Book</h1>" in page
    assert "<title>RRA Portfolio — 130/30 RRG rules book</title>" in page
    assert "<blockquote>" not in page
    assert "docs/rra/portfolio_backtest.json" in page
    # footer clause is line-wrapped in the template
    assert "regenerated by the\nweekly publish pipeline" in page


def test_render_engine_flag_listed():
    bt = _backtest(["2020-01-03", "2020-01-10"])
    page = rh.render(bt)
    assert "park_fallback:SGOV-&gt;SPY" in page


# ------------------------------------------------------------------
# main() CLI — --no-overlay + --out (T7 companion invocation)
# ------------------------------------------------------------------


def test_main_no_overlay_companion_render(tmp_path):
    dates = ["2020-01-03", "2020-01-10", "2026-05-15"]
    bt_path = tmp_path / "portfolio_longwindow.json"
    import json
    bt_path.write_text(json.dumps(_backtest(dates)), encoding="utf-8")
    reports = tmp_path / "rra"
    reports.mkdir()
    _write_report_md(reports, "2026-05-15")
    out = tmp_path / "portfolio_longwindow.html"
    rc = rh.main(["--backtest", str(bt_path), "--no-overlay",
                  "--reports-dir", str(reports), "--out", str(out),
                  "--title", "Companion", "--lede", "not the book"])
    assert rc == 0
    page = out.read_text(encoding="utf-8")
    assert "<h1>Companion</h1>" in page
    assert "not the book" in page
    assert page.count("week report</a>") == 1
    # no overlay series and no overlay flag when --no-overlay skips it
    assert "Net-call" not in page
    assert "portfolio_overlay.yaml" not in page


def test_main_overlay_absent_degrades_to_flag(tmp_path):
    import json
    bt_path = tmp_path / "bt.json"
    bt_path.write_text(json.dumps(_backtest(["2026-05-15",
                                             "2026-05-22"])),
                       encoding="utf-8")
    out = tmp_path / "page.html"
    rc = rh.main(["--backtest", str(bt_path),
                  "--overlay", str(tmp_path / "absent.yaml"),
                  "--reports-dir", str(tmp_path), "--out", str(out)])
    assert rc == 0
    page = out.read_text(encoding="utf-8")
    assert "overlay series omitted" in page
