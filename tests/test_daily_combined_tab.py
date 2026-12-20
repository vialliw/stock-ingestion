"""Tests for the "Daily Volume Acceleration/Deceleration" tab in
``scripts/report_app.py`` — the daily granularity of the shared
``_render_volume_combined_tab`` renderer (``_VOLUME_GRANS["day"]``,
``dc2_*`` widget keys).

The tab presents ``build_daily_combined_sql`` — the same combined
volume-regime report as the weekly tab, classified per *session*
instead of per week.  These tests cover:

* the daily SQL builders (``_daily_cte_prefix`` /
  ``build_daily_combined_sql`` / ``build_daily_history_sql`` /
  ``build_day_list_sql``) — pure, no Streamlit;
* granularity parameterization of the shared builders
  (``_DC2_DISPLAY_COLUMNS``, ``pfx``/``avg_col`` spec params);
* the renderer end to end through a key-dispatching MagicMock ``st``
  (same harness pattern as
  ``tests/test_enhanced_weekly_combined_tab.py``) with
  ``cached_fetch_dataframe`` monkeypatched to fixture frames;
* tab wiring: weekly tab first, daily tab second, Deep Dive last.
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
# Fixture frames — match the build_daily_combined_sql / history /
# day-list output columns.
# ------------------------------------------------------------------


def _daily_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Ticker": ["ORCL", "SHOP", "XYZ", "ABC"],
            "day_start": pd.to_datetime(
                ["2026-12-18", "2026-12-18", "2026-12-18", "2026-12-18"]
            ),
            "latest_day": pd.to_datetime(["2026-12-18"] * 4),
            "latest_close": [210.50, 80.10, 5.00, 30.00],
            "pct_change": [4.10, 2.20, -1.10, -3.40],
            "latest_volume": [115_747_356.0, 20_000_000.0, 950_000.0, 4_000_000.0],
            "avg_day_volume": [40_000_000.0, 10_000_000.0, 2_000_000.0, 5_000_000.0],
            "rvol": [2.89, 2.00, 0.48, 0.80],
            "latest_dollar_volume": [
                19_150_918_425.0,
                500_000_000.0,
                1_000_000.0,
                30_000_000.0,
            ],
            "avg_dollar_volume": [8e9, 6e8, 2e6, 4e7],
            "relative_dollar_vol": [2.39, 0.83, 0.50, 0.75],
            "volume_regime": [
                "Strong Acceleration",
                "Acceleration",
                "Strong Deceleration",
                "Deceleration",
            ],
        }
    )


def _days_df() -> pd.DataFrame:
    """Session dates as build_day_list_sql returns (DESC)."""
    return pd.DataFrame(
        {
            "day": pd.to_datetime(
                ["2026-12-18", "2026-12-17", "2026-12-16"]
            )
        }
    )


def _history_df() -> pd.DataFrame:
    """Newest-first daily OHLCV history as build_daily_history_sql
    returns it."""
    return pd.DataFrame(
        {
            "day_start": pd.to_datetime(
                ["2026-12-18", "2026-12-17", "2026-12-16"]
            ),
            "day_open": [205.0, 198.0, 190.0],
            "day_high": [215.0, 208.0, 199.0],
            "day_low": [200.0, 196.0, 185.0],
            "day_close": [210.5, 205.0, 198.0],
            "day_volume": [115e6, 90e6, 80e6],
        }
    )


# ------------------------------------------------------------------
# Fake st harness — key-dispatching MagicMock (same pattern as the
# weekly tab tests), dc2_* defaults.
# ------------------------------------------------------------------

_DC2_DEFAULTS = {
    "dc2_lookback": 30,
    "dc2_top_k": 50,
    "dc2_strong_accel": 2.5,
    "dc2_accel": 1.8,
    "dc2_decel": 0.7,
    "dc2_strong_decel": 0.5,
    "dc2_regime_filter": list(report_app._WC2_REGIMES),
    "dc2_search": "",
    "dc2_refresh": False,
}


def _fake_st(overrides=None, session_state=None, selection=None):
    """MagicMock ``st`` for ``_render_daily_combined_enhanced_tab``.

    ``selection`` is returned verbatim by ``st.dataframe`` — pass a
    ``SimpleNamespace(selection=SimpleNamespace(rows=[i]))`` to emulate
    a row click, or None for no selection.
    """
    overrides = dict(overrides or {})
    session = session_state if session_state is not None else {}
    st = MagicMock()
    st.session_state = session
    st.columns.side_effect = lambda spec: tuple(
        MagicMock()
        for _ in range(spec if isinstance(spec, int) else len(spec))
    )

    def _resolve(key, fallback):
        return session.get(key, overrides.get(key, fallback))

    st.number_input.side_effect = lambda label, **kw: _resolve(
        kw["key"], kw.get("value")
    )
    st.multiselect.side_effect = lambda label, options=None, **kw: _resolve(
        kw["key"], kw.get("default", list(options or []))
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


_NO_DAYS = object()


def _patch_fetch(monkeypatch, df, hist=None, days=_NO_DAYS):
    """Replace ``cached_fetch_dataframe`` with a recorder: returns
    ``hist`` for the per-ticker history query, ``days`` for the as-of
    day-list query (``_days_df()`` by default — pass ``days=None`` to
    emulate the list fetch failing), ``df`` otherwise."""
    if days is _NO_DAYS:
        days = _days_df()
    calls = []

    def fake_fetch(st, sql, config):
        calls.append(sql)
        if "AS day_start" in sql and "Ticker = '" in sql:
            return hist
        if "AS day FROM daily_close" in sql:
            return days
        return df

    monkeypatch.setattr(report_app, "cached_fetch_dataframe", fake_fetch)
    return calls


def _captions(st):
    return [str(c.args[0]) for c in st.caption.call_args_list]


def _metrics(st):
    return {c.args[0]: c.args[1] for c in st.metric.call_args_list}


def _widget_keys(st):
    """Every widget key the renderer used across widget families."""
    keys = set()
    for attr in (
        "number_input",
        "multiselect",
        "selectbox",
        "text_input",
        "button",
        "download_button",
        "dataframe",
    ):
        mock = getattr(st, attr)
        for call in mock.call_args_list:
            key = call.kwargs.get("key")
            if key:
                keys.add(key)
    return keys


# ==================================================================
# SQL builders
# ==================================================================


class TestBuildDailyCombinedSql:
    def test_cte_structure(self):
        sql = report_app.build_daily_combined_sql()
        # Day bars come straight from daily_close — no week bucketing.
        assert "DATE_TRUNC" not in sql
        assert "Date AS day_start" in sql
        assert "last_n_days" in sql
        assert "day_rank <= 30" in sql
        assert "latest_day" in sql
        assert "avg_day_volume" in sql
        assert "avg_day_trade_money" in sql
        # Close-to-close change via LAG over sessions.
        assert "LAG(day_close) OVER (PARTITION BY Ticker ORDER BY day_start)" in sql
        assert "day_pct_change" in sql

    def test_regime_case_and_filters(self):
        sql = report_app.build_daily_combined_sql()
        for regime in report_app._WC2_REGIMES:
            assert f"'{regime}'" in sql
        assert "dollar_rank <= 50" in sql
        # Default = unbounded.
        assert "Date <=" not in sql

    def test_as_of_bounds_daily_base(self):
        sql = report_app.build_daily_combined_sql(as_of="2026-12-11")
        assert "WHERE Date <= '2026-12-11'" in sql

    def test_custom_params_flow(self):
        sql = report_app.build_daily_combined_sql(
            lookback=20, top_k=25, accel=2.0
        )
        assert "day_rank <= 20" in sql
        assert "dollar_rank <= 25" in sql
        assert ">= 2.0 THEN 'Acceleration'" in sql

    def test_bad_params_raise(self):
        with pytest.raises((ValueError, TypeError)):
            report_app.build_daily_combined_sql(lookback="x")
        with pytest.raises((ValueError, TypeError)):
            report_app.build_daily_combined_sql(top_k=None)
        for bad in ("2026/12/11", "Dec 11", "'; DROP", 20261211):
            with pytest.raises(ValueError):
                report_app.build_daily_combined_sql(as_of=bad)


class TestBuildDailyHistorySql:
    def test_columns_and_order(self):
        sql = report_app.build_daily_history_sql("AAPL")
        for col in (
            "day_start",
            "day_open",
            "day_high",
            "day_low",
            "day_close",
            "day_volume",
        ):
            assert f"AS {col}" in sql
        assert "WHERE Ticker = 'AAPL'" in sql
        assert "ORDER BY day_start DESC LIMIT 30" in sql
        assert "Date <=" not in sql

    def test_as_of_bounds_history(self):
        sql = report_app.build_daily_history_sql(
            "AAPL", as_of="2026-12-11"
        )
        assert "WHERE Ticker = 'AAPL' AND Date <= '2026-12-11'" in sql

    def test_validation(self):
        for bad in ("AAPL'; DROP", "", "ticker with space", None):
            with pytest.raises(ValueError):
                report_app.build_daily_history_sql(bad)
        for bad in (0, -3, "30"):
            with pytest.raises((ValueError, TypeError)):
                report_app.build_daily_history_sql("AAPL", bad)
        for bad in ("2026/12/11", "Dec 11", 20261211):
            with pytest.raises(ValueError):
                report_app.build_daily_history_sql("AAPL", as_of=bad)


class TestBuildDayListSql:
    def test_contents(self):
        sql = report_app.build_day_list_sql()
        # DISTINCT — one row per ticker would otherwise consume the
        # whole LIMIT on the newest day.
        assert "SELECT DISTINCT Date AS day FROM daily_close" in sql
        assert "ORDER BY day DESC" in sql
        assert "LIMIT 260" in sql

    def test_bad_limit_raises(self):
        for bad in (0, -1, "260"):
            with pytest.raises((ValueError, TypeError)):
                report_app.build_day_list_sql(bad)


class TestPeriodEndOptions:
    def test_day_column(self):
        opts = report_app._period_end_options(_days_df(), "day")
        assert [str(d) for d in opts] == [
            "2026-12-18",
            "2026-12-17",
            "2026-12-16",
        ]

    def test_missing_and_none(self):
        assert report_app._period_end_options(None, "day") == []
        assert (
            report_app._period_end_options(pd.DataFrame({"x": [1]}), "day")
            == []
        )
        # week_end still works through the same helper.
        assert report_app._period_end_options(
            pd.DataFrame({"week_end": pd.to_datetime(["2026-12-18"])}),
            "week_end",
        )


# ==================================================================
# Granularity parameterization of the shared builders
# ==================================================================


class TestGranularityWiring:
    def test_gran_specs_complete(self):
        for gran in ("week", "day"):
            g = report_app._VOLUME_GRANS[gran]
            for key in (
                "key_pfx",
                "combined_sql",
                "history_sql",
                "list_sql",
                "list_col",
                "latest_col",
                "avg_vol_col",
                "display_columns",
                "candle_pfx",
                "sheet",
                "filename",
                "csv_name",
                "guide",
            ):
                assert key in g, f"{gran} missing {key}"
        assert report_app._VOLUME_GRANS["week"]["key_pfx"] == "wc2_"
        assert report_app._VOLUME_GRANS["day"]["key_pfx"] == "dc2_"

    def test_display_map_swaps_period_column(self):
        disp = report_app.build_enhanced_display_df(
            _daily_df(), columns=report_app._DC2_DISPLAY_COLUMNS
        )
        assert "Date" in disp.columns
        assert "Week" not in disp.columns

    def test_candle_spec_day_prefix(self):
        spec = report_app._enhanced_candlestick_spec(
            _history_df(), pfx="day", noun="Day", axis_title="Daily close"
        )
        candle = spec["vconcat"][0]
        wick = candle["layer"][0]["encoding"]["y"]
        assert wick["field"] == "day_low"
        assert wick["axis"]["title"] == "Daily close"
        body = candle["layer"][1]["encoding"]
        assert body["y"]["field"] == "day_open"
        assert body["y2"]["field"] == "day_close"
        cond = body["color"]["condition"]["test"]
        assert cond == "datum.day_open < datum.day_close"
        assert body["tooltip"][0]["title"] == "Day"
        vol = spec["vconcat"][1]["encoding"]["y"]
        assert vol["field"] == "day_volume"

    def test_grouped_spec_day_avg_col(self):
        spec = report_app._enhanced_volume_grouped_spec(
            _daily_df(), avg_col="avg_day_volume"
        )
        fold = spec["transform"][0]["fold"]
        assert fold == ["latest_volume", "avg_day_volume"]
        domain = spec["encoding"]["color"]["scale"]["domain"]
        assert domain == ["Latest", "Avg"]


# ==================================================================
# Renderer end to end
# ==================================================================


class TestRenderEndToEnd:
    def test_happy_path_kpis_header_and_widgets(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _daily_df())
        st = _fake_st()
        report_app._render_daily_combined_enhanced_tab(
            st, _config(tmp_path)
        )

        # Two fetches: the as-of day list, then the combined report.
        assert len(calls) == 2
        assert "AS day FROM daily_close" in calls[0]
        assert "latest_day" in calls[1]
        # Default = newest day = unbounded SQL.
        assert "Date <=" not in calls[1]

        # Header: session date + lookback-in-days + top-K.
        cap = _captions(st)[0]
        assert "Session ending Dec 18, 2026" in cap
        assert "Lookback 30D" in cap
        assert "Liquidity Top 50" in cap

        # KPI strip identical to the weekly tab's.
        metrics = _metrics(st)
        assert metrics["Total Screened"] == 4
        assert metrics["Regime Split"] == (
            "1 StrAcc · 1 Acc · 1 StrDec · 1 Dec"
        )
        assert "Top Performer" in metrics

        # All widget keys dc2_* — no collision with the weekly tab.
        keys = _widget_keys(st)
        assert {
            "dc2_lookback",
            "dc2_top_k",
            "dc2_strong_accel",
            "dc2_accel",
            "dc2_decel",
            "dc2_strong_decel",
            "dc2_refresh",
            "dc2_regime_filter",
            "dc2_as_of_day",
            "dc2_search",
            "dc2_table",
            "dc2_download",
            "dc2_csv_download",
        } <= keys
        assert all(k.startswith("dc2_") for k in keys)

        # Table + four charts + two exports.
        assert st.dataframe.call_count == 1
        assert st.vega_lite_chart.call_count == 4
        assert st.download_button.call_count == 2
        names = [
            c.kwargs["file_name"]
            for c in st.download_button.call_args_list
        ]
        assert "daily_combined_regimes.xlsx" in names
        assert "daily_combined_regimes.csv" in names

    def test_as_of_selectbox_defaults_to_latest_day(
        self, tmp_path, monkeypatch
    ):
        _patch_fetch(monkeypatch, _daily_df())
        st = _fake_st()
        report_app._render_daily_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        sb = [
            c
            for c in st.selectbox.call_args_list
            if c.kwargs.get("key") == "dc2_as_of_day"
        ]
        assert len(sb) == 1
        assert sb[0].args[0] == "As of day ending"
        options = sb[0].args[1]
        assert [str(d) for d in options] == [
            "2026-12-18",
            "2026-12-17",
            "2026-12-16",
        ]
        fmt = sb[0].kwargs["format_func"]
        assert fmt(options[0]) == "2026/12/18"

    def test_as_of_selection_bounds_main_and_history_sql(
        self, tmp_path, monkeypatch
    ):
        import datetime as _dt

        calls = _patch_fetch(monkeypatch, _daily_df(), _history_df())
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[0]))
        st = _fake_st(
            selection=sel,
            overrides={"dc2_as_of_day": _dt.date(2026, 12, 17)},
        )
        report_app._render_daily_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        main_sql = [c for c in calls if "latest_day" in c][0]
        assert "WHERE Date <= '2026-12-17'" in main_sql
        hist_sql = [c for c in calls if "WHERE Ticker = '" in c][0]
        assert "AND Date <= '2026-12-17'" in hist_sql
        assert "Ticker = 'ORCL'" in hist_sql

    def test_days_fetch_failure_hides_selectbox(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _daily_df(), days=None)
        st = _fake_st()
        report_app._render_daily_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        assert st.selectbox.call_count == 0
        main_sql = [c for c in calls if "latest_day" in c][0]
        assert "Date <=" not in main_sql
        assert _metrics(st)

    def test_selection_renders_daily_candles(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _daily_df(), _history_df())
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[1]))
        st = _fake_st(selection=sel)
        report_app._render_daily_combined_enhanced_tab(
            st, _config(tmp_path)
        )

        # Detail card header for SHOP (row 1 = Acceleration).
        headers = [str(c.args[0]) for c in st.markdown.call_args_list]
        assert "### SHOP — Acceleration" in headers
        detail = [h for h in headers if "**RVOL**" in h]
        assert detail and "**Δ day**" in detail[0]

        # 5th chart is the detail-card candlestick with day_* fields.
        specs = [
            c.args[1] for c in st.vega_lite_chart.call_args_list
        ]
        candle = [s for s in specs if "vconcat" in s]
        assert len(candle) == 1
        assert (
            candle[0]["vconcat"][0]["layer"][0]["encoding"]["y"]["field"]
            == "day_low"
        )

        # History query used the dc2 history builder (day bars, no
        # DATE_TRUNC).
        hist_sql = [c for c in calls if "WHERE Ticker = '" in c][0]
        assert "Ticker = 'SHOP'" in hist_sql
        assert "DATE_TRUNC" not in hist_sql

    def test_no_selection_shows_caption(self, tmp_path, monkeypatch):
        calls = _patch_fetch(monkeypatch, _daily_df())
        st = _fake_st()
        report_app._render_daily_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        assert "Select a row to see detail." in _captions(st)
        # No history fetch without a selection.
        assert all("WHERE Ticker = '" not in c for c in calls)

    def test_legend_and_callout_use_day_wording(
        self, tmp_path, monkeypatch
    ):
        _patch_fetch(monkeypatch, _daily_df())
        st = _fake_st()
        report_app._render_daily_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        caps = _captions(st)
        assert any(
            "latest day vol ÷ avg day vol" in c
            and "daily close-to-close change" in c
            for c in caps
        )
        success = [str(c.args[0]) for c in st.success.call_args_list]
        assert success and "on the day." in success[0]

    def test_fetch_none_error_path(self, tmp_path, monkeypatch):
        _patch_fetch(monkeypatch, None)
        st = _fake_st()
        report_app._render_daily_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        errors = [str(c.args[0]) for c in st.error.call_args_list]
        assert any("Could not fetch report data" in e for e in errors)
        assert st.metric.call_count == 0

    def test_fetch_empty_df_info(self, tmp_path, monkeypatch):
        _patch_fetch(monkeypatch, pd.DataFrame())
        st = _fake_st()
        report_app._render_daily_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        infos = [str(c.args[0]) for c in st.info.call_args_list]
        assert "No rows matched the current daily combined report parameters." in infos

    def test_about_expander_has_daily_guide(
        self, tmp_path, monkeypatch
    ):
        _patch_fetch(monkeypatch, _daily_df())
        st = _fake_st()
        report_app._render_daily_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        exp_labels = [
            str(c.args[0]) for c in st.expander.call_args_list
        ]
        assert "About / How to read these reports" in exp_labels
        md = [str(c.args[0]) for c in st.markdown.call_args_list]
        assert report_app.BASIC_GUIDE in md
        assert report_app.DAILY_COMBINED_GUIDE in md
        assert md.index(report_app.BASIC_GUIDE) < md.index(
            report_app.DAILY_COMBINED_GUIDE
        )


# ==================================================================
# Tab wiring
# ==================================================================


class TestTabWiring:
    def test_daily_tab_second_after_weekly(self):
        src = inspect.getsource(report_app.main)
        weekly = src.index('"Weekly Volume Acceleration/Deceleration"')
        daily = src.index('"Daily Volume Acceleration/Deceleration"')
        top25 = src.index('"Daily — Top 25 by Dollar Volume"')
        assert weekly < daily < top25
        assert (
            src.index("_render_daily_combined_enhanced_tab") > daily
        )
        assert src.count("st.tabs(") == 1

    def test_import_safety(self):
        """``import report_app`` must not pull in streamlit."""
        code = (
            "import sys; sys.path.insert(0, r'%s'); import report_app; "
            "assert 'streamlit' not in sys.modules" % SCRIPTS_DIR
        )
        subprocess.run([sys.executable, "-c", code], check=True)
