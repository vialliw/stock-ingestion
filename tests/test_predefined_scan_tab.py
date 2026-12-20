"""Tests for the "Predefined Scan" tab in ``scripts/report_app.py``.

Third tab: two curated Bollinger Band crossover scans —
Bullish "Lower Band Crossover" (the query from
``scripts/query_stock_ingestion_bullish_crossover_bollinger.py``) and
its Bearish "Upper Band Crossover" mirror — rendered as nested
sub-tabs under a shared Weekly/Daily granularity radio, an as-of
selectbox (yyyy/mm/dd labels, newest = latest loaded session) and a
ticker-search field.

Covers:

* ``build_bollinger_scan_sql`` — direction/granularity/parameter
  validation, bullish vs bearish WHERE clauses, weekly vs daily bar
  CTEs, as-of bounding — pure, no Streamlit;
* ``build_scan_display_df`` / ``compute_scan_kpis`` /
  ``_scan_table_styler`` / ``_scan_bar_spec``;
* the Deep Dive hand-off — ``_pds_queue_deep_dive`` sets
  ``dd_symbol`` + arms the jump flag, ``_inject_deep_dive_jump``
  emits the client-side tab click, a NEW row selection queues the
  jump while a repeat selection does not;
* the renderers end to end through a key-dispatching MagicMock ``st``
  (same harness pattern as ``tests/test_daily_combined_tab.py``) with
  ``cached_fetch_dataframe`` monkeypatched to fixture frames;
* tab wiring: "Predefined Scan" third in ``main``, Deep Dive last,
  and the Deep Dive selectbox accepts a pushed out-of-universe
  symbol.
"""

from __future__ import annotations

import inspect
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pandas as pd
import pytest

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import report_app

from src.config import PipelineConfig


def _config(tmp_path) -> PipelineConfig:
    """Config whose DB lives under ``tmp_path``."""
    return PipelineConfig(
        database={
            "duckdb_dir": str(tmp_path),
            "duckdb_filename": "test.duckdb",
        },
        logging={"log_file": str(tmp_path / "logs" / "run.log")},
    )


# ------------------------------------------------------------------
# Fixture frames — match build_bollinger_scan_sql output columns.
# ------------------------------------------------------------------


def _scan_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ticker": ["MEI", "NTNX", "OIS"],
            "bar_start": pd.to_datetime(["2026-12-14"] * 3),
            "last_trade_date": pd.to_datetime(["2026-12-18"] * 3),
            "bar_open": [5.50, 45.03, 6.48],
            "bar_high": [9.20, 50.345, 7.00],
            "bar_low": [5.46, 44.44, 6.30],
            "bar_close": [8.21, 49.82, 6.91],
            "lower_band": [6.8014, 44.2691, 6.8352],
            "mid_band": [13.1548, 62.5838, 8.2310],
            "upper_band": [19.5082, 80.8984, 9.6268],
            "bar_pct_change": [49.27, 10.64, 6.64],
            "band_gap_pct": [20.71, 12.54, 1.09],
        }
    )


def _weeks_df() -> pd.DataFrame:
    """Week-ending dates as build_week_list_sql returns (DESC)."""
    return pd.DataFrame(
        {"week_end": pd.to_datetime(["2026-12-18", "2026-12-11"])}
    )


def _days_df() -> pd.DataFrame:
    return pd.DataFrame(
        {"day": pd.to_datetime(["2026-12-18", "2026-12-17"])}
    )


def _history_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "week_start": pd.to_datetime(
                ["2026-12-14", "2026-12-07", "2026-11-30"]
            ),
            "week_open": [5.5, 5.2, 5.0],
            "week_high": [9.2, 6.0, 5.6],
            "week_low": [5.4, 5.1, 4.9],
            "week_close": [8.2, 5.5, 5.2],
            "week_volume": [1e6, 8e5, 7e5],
        }
    )


# ------------------------------------------------------------------
# Fake st harness — key-dispatching MagicMock (same pattern as the
# daily-combined tab tests), pds_* defaults.
# ------------------------------------------------------------------

_PDS_DEFAULTS = {
    "pds_gran": "Weekly",
    "pds_search": "",
    "pds_len": 20,
    "pds_width": 2.0,
    "pds_refresh": False,
    "pds_bul_dd_open": False,
    "pds_bea_dd_open": False,
}


def _fake_st(overrides=None, session_state=None, selection=None):
    """MagicMock ``st`` for the Predefined Scan renderers.

    ``selection`` is returned verbatim by ``st.dataframe`` — pass a
    ``SimpleNamespace(selection=SimpleNamespace(rows=[i]))`` to
    emulate a row click, or None for no selection.  ``st.tabs``
    returns context-manager mocks (nested sub-tab pair).
    """
    overrides = dict(overrides or {})
    session = session_state if session_state is not None else {}
    st = MagicMock()
    st.session_state = session
    st.columns.side_effect = lambda spec: tuple(
        MagicMock()
        for _ in range(spec if isinstance(spec, int) else len(spec))
    )
    st.tabs.side_effect = lambda labels, **kw: tuple(
        MagicMock() for _ in labels
    )

    def _resolve(key, fallback):
        return session.get(key, overrides.get(key, fallback))

    st.number_input.side_effect = lambda label, **kw: _resolve(
        kw["key"], kw.get("value")
    )
    st.radio.side_effect = lambda label, options=None, **kw: _resolve(
        kw["key"],
        list(options or [])[kw.get("index", 0)] if options else None,
    )
    st.selectbox.side_effect = lambda label, options=None, **kw: _resolve(
        kw["key"],
        list(options or [])[kw.get("index", 0)] if options else None,
    )
    st.text_input.side_effect = lambda label, **kw: _resolve(
        kw["key"], kw.get("value", "")
    )
    st.button.side_effect = lambda label, **kw: _resolve(kw["key"], False)
    st.dataframe.side_effect = lambda *a, **kw: selection
    return st


_NO_WEEKS = object()


def _patch_fetch(
    monkeypatch, df, hist=None, weeks=_NO_WEEKS, days=_NO_WEEKS
):
    """Replace ``cached_fetch_dataframe`` with a recorder: ``hist``
    for the per-ticker history query, ``weeks``/``days`` for the as-of
    list queries (defaults provided — pass ``None`` to emulate the
    list fetch failing), ``df`` otherwise."""
    if weeks is _NO_WEEKS:
        weeks = _weeks_df()
    if days is _NO_WEEKS:
        days = _days_df()
    calls = []

    def fake_fetch(st, sql, config):
        calls.append(sql)
        if "AS week_open" in sql and "Ticker = '" in sql:
            return hist
        if "AS day_open" in sql and "Ticker = '" in sql:
            return hist
        if "AS week_end" in sql:
            return weeks
        if "AS day FROM daily_close" in sql:
            return days
        return df

    monkeypatch.setattr(report_app, "cached_fetch_dataframe", fake_fetch)
    return calls


def _captions(st):
    return [str(c.args[0]) for c in st.caption.call_args_list]


def _metric_labels(st):
    return [c.args[0] for c in st.metric.call_args_list]


# ==================================================================
# build_bollinger_scan_sql
# ==================================================================


class TestBuildBollingerScanSql:
    def test_bullish_weekly_matches_script_shape(self):
        sql = report_app.build_bollinger_scan_sql()
        assert "date_trunc('week', trade_date)" in sql
        assert "ROWS BETWEEN 19 PRECEDING AND CURRENT ROW" in sql
        # Bullish candle + lower-band reversal crossover.
        assert "bar_close > bar_open" in sql
        assert "prev_bar_close <= prev_lower_band" in sql
        assert "bar_close > lower_band" in sql
        assert "n_bars >= 20" in sql
        assert "bar_start = latest_bar_start" in sql
        assert "ORDER BY bar_pct_change DESC, ticker" in sql
        # Distance beyond the lower band.
        assert "(bar_close - lower_band)" in sql

    def test_bearish_is_upper_band_mirror(self):
        sql = report_app.build_bollinger_scan_sql(direction="bearish")
        assert "bar_close < bar_open" in sql
        assert "prev_bar_close >= prev_upper_band" in sql
        assert "bar_close < upper_band" in sql
        assert "(upper_band - bar_close)" in sql
        assert "ORDER BY bar_pct_change ASC, ticker" in sql
        # Mirror must not retain the bullish conditions.
        assert "bar_close > lower_band" not in sql
        assert "prev_bar_close <= prev_lower_band" not in sql

    def test_daily_granularity_uses_session_bars(self):
        sql = report_app.build_bollinger_scan_sql(granularity="day")
        assert "date_trunc" not in sql
        assert "trade_date AS bar_start" in sql
        assert "GROUP BY" not in sql.split("bb AS")[0]

    def test_output_columns(self):
        sql = report_app.build_bollinger_scan_sql()
        for col in (
            "ticker",
            "bar_start",
            "last_trade_date",
            "bar_open",
            "bar_high",
            "bar_low",
            "bar_close",
            "lower_band",
            "mid_band",
            "upper_band",
            "bar_pct_change",
            "band_gap_pct",
        ):
            assert f"AS {col}" in sql or f"{col}," in sql or col == "ticker"

    def test_as_of_bounds_daily_clean(self):
        sql = report_app.build_bollinger_scan_sql(as_of="2026-12-11")
        assert "AND trade_date <= '2026-12-11'" in sql

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"direction": "sideways"},
            {"granularity": "month"},
            {"length": 2},
            {"length": 500},
            {"length": "abc"},
            {"width": 0},
            {"width": -1.0},
            {"width": "wide"},
            {"as_of": "12/11/2026"},
            {"as_of": "2026-12-11; DROP TABLE x"},
        ],
    )
    def test_bad_params_raise(self, kwargs):
        with pytest.raises((TypeError, ValueError)):
            report_app.build_bollinger_scan_sql(**kwargs)


# ==================================================================
# Display frame / KPIs / styler / spec
# ==================================================================


class TestDisplayAndKpis:
    def test_display_df_renames_and_dates(self):
        disp = report_app.build_scan_display_df(_scan_df(), "Week")
        assert list(disp.columns) == [
            "Ticker",
            "Week",
            "Close",
            "Δ %",
            "Band gap %",
            "Lower",
            "Mid",
            "Upper",
        ]
        assert disp["Week"].iloc[0].isoformat() == "2026-12-14"
        assert disp["Close"].dtype.kind == "f"

    def test_display_df_daily_label(self):
        disp = report_app.build_scan_display_df(_scan_df(), "Date")
        assert "Date" in disp.columns and "Week" not in disp.columns

    def test_kpis_bullish_top_is_max(self):
        kpis = report_app.compute_scan_kpis(_scan_df(), "bullish")
        assert kpis["rows"] == 3
        assert kpis["top_ticker"] == "MEI"
        assert kpis["top_pct"] == pytest.approx(49.27)
        assert kpis["avg_pct"] == pytest.approx(
            (49.27 + 10.64 + 6.64) / 3
        )
        assert kpis["avg_gap"] == pytest.approx(
            (20.71 + 12.54 + 1.09) / 3
        )

    def test_kpis_bearish_top_is_min(self):
        df = _scan_df()
        df["bar_pct_change"] = [-10.35, -5.14, -3.06]
        kpis = report_app.compute_scan_kpis(df, "bearish")
        assert kpis["top_ticker"] == "MEI"
        assert kpis["top_pct"] == pytest.approx(-10.35)

    def test_kpis_empty_and_none(self):
        for frame in (None, pd.DataFrame()):
            kpis = report_app.compute_scan_kpis(frame)
            assert kpis["rows"] == 0
            assert kpis["top_ticker"] is None
            assert kpis["avg_pct"] is None

    def test_styler_and_spec_smoke(self):
        disp = report_app.build_scan_display_df(_scan_df(), "Week")
        styler = report_app._scan_table_styler(disp, date_col="Week")
        assert styler is not None
        spec = report_app._scan_bar_spec(
            _scan_df(), "bar_pct_change", "Weekly Δ %", "#1a9850"
        )
        assert spec["encoding"]["x"]["sort"] is None
        assert spec["encoding"]["y"]["field"] == "bar_pct_change"


# ==================================================================
# Deep Dive hand-off
# ==================================================================


class TestDeepDiveHandoff:
    def test_queue_sets_symbol_and_flag(self):
        session = {}
        st = MagicMock()
        st.session_state = session
        report_app._pds_queue_deep_dive(st, "MEI")
        assert session["dd_symbol"] == "MEI"
        assert session[report_app._PDS_JUMP_FLAG] is True

    def test_inject_emits_tab_click(self):
        st = MagicMock()
        report_app._inject_deep_dive_jump(st)
        st.components.v1.html.assert_called_once()
        script = st.components.v1.html.call_args.args[0]
        assert '"Deep Dive"' in script
        assert 'data-baseweb="tab"' in script
        assert ".click()" in script


# ==================================================================
# Scan section renderer (fake st)
# ==================================================================


class TestScanSectionRender:
    def test_happy_path_kpis_table_charts_exports(
        self, tmp_path, monkeypatch
    ):
        _patch_fetch(monkeypatch, _scan_df())
        st = _fake_st()
        report_app._render_bollinger_scan_section(
            st,
            _config(tmp_path),
            "bullish",
            "week",
            length=20,
            width=2.0,
            as_of=None,
            search="",
        )
        labels = _metric_labels(st)
        assert labels == [
            "Signals",
            "Avg Δ %",
            "Avg band gap",
            "Strongest reversal",
        ]
        st.dataframe.assert_called_once()
        assert st.dataframe.call_args.kwargs["selection_mode"] == (
            "single-row"
        )
        assert st.vega_lite_chart.call_count == 2  # Δ% + band gap bars
        assert st.download_button.call_count == 2
        st.error.assert_not_called()

    def test_row_click_queues_deep_dive_jump(
        self, tmp_path, monkeypatch
    ):
        _patch_fetch(monkeypatch, _scan_df(), hist=_history_df())
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[1]))
        session = {}
        st = _fake_st(selection=sel, session_state=session)
        report_app._render_bollinger_scan_section(
            st,
            _config(tmp_path),
            "bullish",
            "week",
            length=20,
            width=2.0,
            as_of=None,
            search="",
        )
        assert session["dd_symbol"] == "NTNX"
        assert session[report_app._PDS_JUMP_FLAG] is True
        assert session["pds_bul_sel_ticker"] == "NTNX"

    def test_repeat_selection_does_not_requeue(
        self, tmp_path, monkeypatch
    ):
        _patch_fetch(monkeypatch, _scan_df(), hist=_history_df())
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[1]))
        session = {"pds_bul_sel_ticker": "NTNX"}
        st = _fake_st(selection=sel, session_state=session)
        report_app._render_bollinger_scan_section(
            st,
            _config(tmp_path),
            "bullish",
            "week",
            length=20,
            width=2.0,
            as_of=None,
            search="",
        )
        assert "dd_symbol" not in session
        assert report_app._PDS_JUMP_FLAG not in session
        # Card still renders (return trip from Deep Dive).
        assert any("NTNX" in str(c) for c in st.markdown.call_args_list)

    def test_open_button_requeues(self, tmp_path, monkeypatch):
        _patch_fetch(monkeypatch, _scan_df(), hist=_history_df())
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[0]))
        session = {"pds_bul_sel_ticker": "MEI"}
        st = _fake_st(
            selection=sel,
            session_state=session,
            overrides={"pds_bul_dd_open": True},
        )
        report_app._render_bollinger_scan_section(
            st,
            _config(tmp_path),
            "bullish",
            "week",
            length=20,
            width=2.0,
            as_of=None,
            search="",
        )
        assert session["dd_symbol"] == "MEI"
        assert session[report_app._PDS_JUMP_FLAG] is True

    def test_bearish_labels_and_order(self, tmp_path, monkeypatch):
        _patch_fetch(monkeypatch, _scan_df())
        st = _fake_st()
        report_app._render_bollinger_scan_section(
            st,
            _config(tmp_path),
            "bearish",
            "day",
            length=20,
            width=2.0,
            as_of=None,
            search="",
        )
        assert "Sharpest breakdown" in _metric_labels(st)
        assert any(
            "Daily" in c for c in _captions(st)
        )

    def test_search_filters_rows(self, tmp_path, monkeypatch):
        calls = _patch_fetch(monkeypatch, _scan_df())
        st = _fake_st(overrides={"pds_search": "mei"})
        report_app._render_bollinger_scan_section(
            st,
            _config(tmp_path),
            "bullish",
            "week",
            length=20,
            width=2.0,
            as_of=None,
            search="mei",
        )
        # Ticker copy list holds only the filtered ticker.
        code_blocks = [str(c.args[0]) for c in st.code.call_args_list]
        assert code_blocks == ["MEI"]

    def test_fetch_none_error_path(self, tmp_path, monkeypatch):
        _patch_fetch(monkeypatch, None)
        st = _fake_st()
        report_app._render_bollinger_scan_section(
            st,
            _config(tmp_path),
            "bullish",
            "week",
            length=20,
            width=2.0,
            as_of=None,
            search="",
        )
        st.error.assert_called_once()

    def test_empty_df_info(self, tmp_path, monkeypatch):
        _patch_fetch(monkeypatch, pd.DataFrame())
        st = _fake_st()
        report_app._render_bollinger_scan_section(
            st,
            _config(tmp_path),
            "bullish",
            "week",
            length=20,
            width=2.0,
            as_of=None,
            search="",
        )
        st.info.assert_called_once()
        assert "bullish" in str(st.info.call_args.args[0]).lower()


# ==================================================================
# Tab renderer (fake st) — filters row, params, nested tabs, jump.
# ==================================================================


class TestPredefinedScanTab:
    def test_weekly_default_selects_week_sql(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _scan_df())
        st = _fake_st()
        report_app._render_predefined_scan_tab(st, _config(tmp_path))
        scan_sql = [s for s in calls if "ranked" in s]
        assert len(scan_sql) == 2  # bullish + bearish
        assert all("date_trunc('week'" in s for s in scan_sql)

    def test_daily_granularity_uses_day_queries(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _scan_df())
        st = _fake_st(overrides={"pds_gran": "Daily"})
        report_app._render_predefined_scan_tab(st, _config(tmp_path))
        scan_sql = [s for s in calls if "ranked" in s]
        assert len(scan_sql) == 2
        assert all("date_trunc" not in s for s in scan_sql)
        # Day list query fed the as-of dropdown.
        assert any("AS day FROM daily_close" in s for s in calls)

    def test_as_of_default_is_latest_session(
        self, tmp_path, monkeypatch
    ):
        """Default selectbox index 0 = newest period = unbounded SQL
        (the latest loaded session — last Friday when current)."""
        calls = _patch_fetch(monkeypatch, _scan_df())
        st = _fake_st()
        report_app._render_predefined_scan_tab(st, _config(tmp_path))
        sel = st.selectbox.call_args
        assert sel.args[0] == "As of"
        fmt = sel.kwargs["format_func"]
        import datetime

        assert fmt(datetime.date(2026, 12, 18)) == "2026/12/18"
        # No as_of bound in the default scan SQL.
        scan_sql = [s for s in calls if "ranked" in s]
        assert all("trade_date <=" not in s for s in scan_sql)

    def test_as_of_selection_bounds_sql(self, tmp_path, monkeypatch):
        calls = _patch_fetch(monkeypatch, _scan_df())
        import datetime

        st = _fake_st(overrides={"pds_as_of": datetime.date(2026, 12, 11)})
        report_app._render_predefined_scan_tab(st, _config(tmp_path))
        scan_sql = [s for s in calls if "ranked" in s]
        assert all("trade_date <= '2026-12-11'" in s for s in scan_sql)

    def test_weeks_fetch_failure_hides_selectbox(
        self, tmp_path, monkeypatch
    ):
        _patch_fetch(monkeypatch, _scan_df(), weeks=None)
        st = _fake_st()
        report_app._render_predefined_scan_tab(st, _config(tmp_path))
        st.selectbox.assert_not_called()
        st.error.assert_not_called()

    def test_jump_flag_consumption(self, tmp_path, monkeypatch):
        _patch_fetch(monkeypatch, _scan_df(), hist=_history_df())
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[0]))
        session = {}
        st = _fake_st(selection=sel, session_state=session)
        report_app._render_predefined_scan_tab(st, _config(tmp_path))
        # Flag consumed -> JS tab-click emitted once.
        assert session[report_app._PDS_JUMP_FLAG] is False
        st.components.v1.html.assert_called_once()
        assert session["dd_symbol"] == "MEI"

    def test_no_selection_no_jump(self, tmp_path, monkeypatch):
        _patch_fetch(monkeypatch, _scan_df())
        st = _fake_st()
        report_app._render_predefined_scan_tab(st, _config(tmp_path))
        st.components.v1.html.assert_not_called()

    def test_about_expander_renders_guide(self, tmp_path, monkeypatch):
        _patch_fetch(monkeypatch, _scan_df())
        st = _fake_st()
        report_app._render_predefined_scan_tab(st, _config(tmp_path))
        labels = [str(c.args[0]) for c in st.expander.call_args_list]
        assert "Parameters" in labels
        assert "About / How to read these scans" in labels
        bodies = [str(c.args[0]) for c in st.markdown.call_args_list]
        assert any("Lower Band Crossover" in b for b in bodies)


# ==================================================================
# Tab wiring
# ==================================================================


class TestTabWiring:
    def test_predefined_scan_third_deep_dive_last(self):
        src = inspect.getsource(report_app.main)
        weekly = src.index('"Weekly Volume Acceleration/Deceleration"')
        daily = src.index('"Daily Volume Acceleration/Deceleration"')
        scan = src.index('"Predefined Scan"')
        top25 = src.index('"Daily — Top 25 by Dollar Volume"')
        deep_dive = src.index('"Deep Dive"')
        correlation = src.index('"Correlation"')
        assert weekly < daily < scan < top25
        assert correlation < deep_dive  # Deep Dive still last
        assert src.index("_render_predefined_scan_tab") > scan

    def test_nested_scan_subtabs(self):
        src = inspect.getsource(report_app._render_predefined_scan_tab)
        assert '"Bullish — Lower Band Crossover"' in src
        assert '"Bearish — Upper Band Crossover"' in src
        assert src.count("st.tabs(") == 1

    def test_main_still_single_toplevel_tabs(self):
        src = inspect.getsource(report_app.main)
        assert src.count("st.tabs(") == 1
        assert "st.navigation" not in src

    def test_deep_dive_accepts_pushed_symbol(self):
        """The Deep Dive selectbox options include a session-pushed
        symbol outside the configured universe."""
        src = inspect.getsource(report_app._render_deep_dive_tab)
        assert "symbol_options" in src
        assert 'st.session_state.get("dd_symbol")' in src

    def test_import_safety(self):
        """``import report_app`` must not pull in streamlit."""
        code = (
            "import sys; sys.path.insert(0, r'%s'); import report_app; "
            "assert 'streamlit' not in sys.modules" % SCRIPTS_DIR
        )
        subprocess.run([sys.executable, "-c", code], check=True)
