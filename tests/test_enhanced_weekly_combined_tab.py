"""Tests for the "Volume Acceleration/Deceleration" tab in
``scripts/report_app.py`` (EWC-T1, renamed from "Weekly — Combined
(Enhanced)" when the three legacy weekly tabs were deleted after the
EWC-T2 verification gate).

The tab is an executive-style presentation of
``build_weekly_combined_sql`` — the same report the deleted legacy
"Weekly — Combined Regimes" tab rendered.  These tests cover:

* the pure module-level builders (KPIs, filter, display frame,
  formatters, Styler, Vega-Lite specs, history SQL) — no Streamlit;
* the renderer end to end through a key-dispatching MagicMock ``st``
  (same harness pattern as ``tests/test_deep_dive_integration.py``)
  with ``cached_fetch_dataframe`` monkeypatched to a fixture frame;
* tab wiring: enhanced tab first, legacy second, Deep Dive last.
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
# Fixture frame — matches the build_weekly_combined_sql output columns.
# Hand-computable KPIs: 4 rows, one per regime.
# ------------------------------------------------------------------


def _combined_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Ticker": ["ORCL", "SHOP", "XYZ", "ABC"],
            "week_start": pd.to_datetime(
                ["2026-12-14", "2026-12-14", "2026-12-14", "2026-12-14"]
            ),
            "latest_week_end": pd.to_datetime(["2026-12-18"] * 4),
            "latest_close": [210.50, 80.10, 5.00, 30.00],
            "pct_change": [23.96, 11.20, -2.10, -8.00],
            "latest_volume": [115_747_356.0, 20_000_000.0, 950_000.0, 4_000_000.0],
            "avg_week_volume": [40_000_000.0, 10_000_000.0, 2_000_000.0, 5_000_000.0],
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


def _weeks_df() -> pd.DataFrame:
    """Week-ending dates as build_week_list_sql returns (DESC)."""
    return pd.DataFrame(
        {
            "week_end": pd.to_datetime(
                ["2026-12-18", "2026-12-11", "2026-12-04"]
            )
        }
    )


def _history_df() -> pd.DataFrame:
    """Newest-first weekly OHLCV history as build_weekly_history_sql
    returns it."""
    return pd.DataFrame(
        {
            "week_start": pd.to_datetime(
                ["2026-12-14", "2026-12-07", "2026-11-30"]
            ),
            "week_open": [205.0, 198.0, 190.0],
            "week_high": [215.0, 208.0, 199.0],
            "week_low": [200.0, 196.0, 185.0],
            "week_close": [210.5, 205.0, 198.0],
            "week_volume": [115e6, 90e6, 80e6],
        }
    )


# ------------------------------------------------------------------
# Fake st harness — key-dispatching MagicMock (LC pattern).  Widget
# values resolve from session_state, then per-test overrides, then the
# app's own defaults, so every ``wc2_*`` control is exercised.
# ------------------------------------------------------------------

_WC2_DEFAULTS = {
    "wc2_lookback": 30,
    "wc2_top_k": 50,
    "wc2_strong_accel": 2.5,
    "wc2_accel": 1.8,
    "wc2_decel": 0.7,
    "wc2_strong_decel": 0.5,
    "wc2_regime_filter": list(report_app._WC2_REGIMES),
    "wc2_search": "",
    "wc2_refresh": False,
}


def _fake_st(overrides=None, session_state=None, selection=None):
    """MagicMock ``st`` for ``_render_weekly_combined_enhanced_tab``.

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


_NO_WEEKS = object()


def _patch_fetch(monkeypatch, df, hist=None, weeks=_NO_WEEKS):
    """Replace ``cached_fetch_dataframe`` with a recorder: returns
    ``hist`` for arg_max history queries, ``weeks`` for the as-of
    week-list query (``_weeks_df()`` by default — pass ``weeks=None``
    to emulate the list fetch failing), ``df`` otherwise."""
    if weeks is _NO_WEEKS:
        weeks = _weeks_df()
    calls = []

    def fake_fetch(st, sql, config):
        calls.append(sql)
        if "arg_max" in sql:
            return hist
        if "AS week_end FROM" in sql:
            return weeks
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
# Pure builders
# ==================================================================


class TestComputeCombinedKpis:
    def test_values(self):
        kpis = report_app.compute_combined_kpis(_combined_df())
        assert kpis["rows"] == 4
        assert kpis["regime_split"] == {
            "Strong Acceleration": 1,
            "Acceleration": 1,
            "Strong Deceleration": 1,
            "Deceleration": 1,
        }
        assert kpis["avg_pct_change"] == pytest.approx(
            (23.96 + 11.20 - 2.10 - 8.00) / 4
        )
        assert kpis["total_dollar_volume"] == pytest.approx(
            19_150_918_425.0 + 500_000_000.0 + 1_000_000.0 + 30_000_000.0
        )
        assert kpis["top_ticker"] == "ORCL"
        assert kpis["top_pct_change"] == pytest.approx(23.96)

    def test_empty_and_missing_columns(self):
        kpis = report_app.compute_combined_kpis(pd.DataFrame())
        assert kpis["rows"] == 0
        assert kpis["regime_split"] == {}
        assert kpis["avg_pct_change"] is None
        assert kpis["total_dollar_volume"] is None
        assert kpis["top_ticker"] is None
        assert kpis["top_pct_change"] is None
        assert report_app.compute_combined_kpis(None)["rows"] == 0

    def test_all_nan_pct_change(self):
        df = _combined_df()
        df["pct_change"] = None
        kpis = report_app.compute_combined_kpis(df)
        assert kpis["top_ticker"] is None
        assert kpis["top_pct_change"] is None


class TestFilterCombinedDf:
    def test_regime_membership_and_order(self):
        df = _combined_df()
        out = report_app.filter_combined_df(
            df, ["Deceleration", "Strong Acceleration"], None
        )
        # Row order of the source frame is preserved, not the arg order.
        assert out["Ticker"].tolist() == ["ORCL", "ABC"]

    def test_search_case_insensitive_substring(self):
        out = report_app.filter_combined_df(_combined_df(), None, "or")
        assert out["Ticker"].tolist() == ["ORCL"]
        out = report_app.filter_combined_df(_combined_df(), None, "B")
        assert out["Ticker"].tolist() == ["ABC"]

    def test_search_is_literal_not_regex(self):
        df = _combined_df()
        df.loc[4] = df.iloc[0].copy()
        df.at[4, "Ticker"] = "BRK.B"
        out = report_app.filter_combined_df(df, None, "BRK.B")
        assert out["Ticker"].tolist() == ["BRK.B"]

    def test_combined_filters(self):
        out = report_app.filter_combined_df(
            _combined_df(), ["Acceleration", "Deceleration"], "sh"
        )
        assert out["Ticker"].tolist() == ["SHOP"]

    def test_no_filters_returns_full_copy(self):
        df = _combined_df()
        out = report_app.filter_combined_df(df, None, None)
        assert len(out) == len(df)
        assert out is not df


class TestFormatHelpers:
    def test_abbrev_volume(self):
        assert report_app._abbrev_volume(1_157_473_560) == "1.16B"
        assert report_app._abbrev_volume(115_700_000) == "115.7M"
        assert report_app._abbrev_volume(950_000) == "950K"
        assert report_app._abbrev_volume(500) == "500"
        for bad in (None, float("nan"), float("inf"), True, "x"):
            assert report_app._abbrev_volume(bad) == "N/A"

    def test_abbrev_dollar(self):
        assert report_app._abbrev_dollar(19_150_918_425) == "$19.15B"
        assert report_app._abbrev_dollar(None) == "N/A"

    def test_signed_pct_and_ratios(self):
        assert report_app._signed_pct(23.961) == "+23.96%"
        assert report_app._signed_pct(-2.1) == "-2.10%"
        assert report_app._signed_pct(None) == "N/A"
        assert report_app._ratio_text(2.5) == "2.50x"
        assert report_app._ratio_text(float("nan")) == "N/A"
        assert report_app._price_text(1234.5) == "1,234.50"
        assert report_app._price_text(0.0) == "0.00"

    def test_regime_split_text(self):
        assert (
            report_app._regime_split_text(
                {
                    "Acceleration": 6,
                    "Deceleration": 1,
                    "Strong Acceleration": 2,
                }
            )
            == "2 StrAcc · 6 Acc · 1 Dec"
        )
        assert report_app._regime_split_text({}) == "N/A"


class TestEnhancedDisplayDf:
    def test_columns_renamed_and_dropped(self):
        disp = report_app.build_enhanced_display_df(_combined_df())
        assert list(disp.columns) == [
            "Ticker",
            "Regime",
            "Week",
            "Close",
            "Δ %",
            "RVOL",
            "Rel $Vol",
            "Volume",
            "$ Volume",
            "Avg $ Vol",
        ]
        # latest_week_end + avg_week_volume dropped; raw names gone.
        assert "latest_week_end" not in disp.columns
        assert "avg_week_volume" not in disp.columns

    def test_numeric_dtypes_preserved_for_sorting(self):
        disp = report_app.build_enhanced_display_df(_combined_df())
        for col in ("Close", "Δ %", "RVOL", "Rel $Vol", "Volume", "$ Volume"):
            assert pd.api.types.is_numeric_dtype(disp[col]), col
        # Week renders as a bare date (00:00:00 stripped).
        assert str(disp["Week"].iloc[0]) == "2026-12-14"

    def test_missing_columns_skipped(self):
        disp = report_app.build_enhanced_display_df(
            _combined_df().drop(columns=["latest_volume", "avg_dollar_volume"])
        )
        assert "Volume" not in disp.columns
        assert "Avg $ Vol" not in disp.columns
        assert "Ticker" in disp.columns

    def test_styler_formats_and_colors(self):
        disp = report_app.build_enhanced_display_df(_combined_df())
        styler = report_app._enhanced_table_styler(
            disp, accel=1.8, strong_accel=2.5, decel=0.7, strong_decel=0.5
        )
        html = styler.to_html()
        for needle in (
            "115.7M",
            "$19.15B",
            "+23.96%",
            "2.89x",
            "2026-12-14",
            "#137a3f",  # Strong Acceleration green
            "#b02318",  # Strong Deceleration red
        ):
            assert needle in html


class TestChartSpecs:
    def test_rvol_bar_thresholds_follow_params(self):
        spec = report_app._enhanced_rvol_bar_spec(
            _combined_df(), accel=1.8, strong_accel=2.5
        )
        layers = spec["layer"]
        assert layers[0]["mark"]["type"] == "bar"
        enc = layers[0]["encoding"]
        assert enc["x"]["field"] == "Ticker"
        assert enc["x"]["sort"] is None
        assert enc["y"]["field"] == "rvol"
        assert enc["color"]["field"] == "volume_regime"
        # Rule layers carry the *passed* thresholds, not constants.
        assert layers[1]["encoding"]["y"]["datum"] == 1.8
        assert layers[2]["encoding"]["y"]["datum"] == 2.5
        custom = report_app._enhanced_rvol_bar_spec(
            _combined_df(), accel=2.0, strong_accel=3.0
        )
        assert custom["layer"][1]["encoding"]["y"]["datum"] == 2.0
        assert custom["layer"][2]["encoding"]["y"]["datum"] == 3.0

    def test_donut_aggregates_by_regime(self):
        spec = report_app._enhanced_regime_donut_spec(_combined_df())
        assert spec["mark"]["type"] == "arc"
        assert spec["encoding"]["theta"]["aggregate"] == "count"
        assert spec["encoding"]["color"]["field"] == "volume_regime"

    def test_quadrant_encodings_and_guides(self):
        spec = report_app._enhanced_quadrant_spec(_combined_df())
        circle = spec["layer"][2]
        assert circle["mark"]["type"] == "circle"
        enc = circle["encoding"]
        assert enc["x"]["field"] == "pct_change"
        assert enc["y"]["field"] == "relative_dollar_vol"
        assert enc["size"]["field"] == "latest_dollar_volume"
        assert enc["color"]["field"] == "volume_regime"
        assert any("Ticker" == t["field"] for t in enc["tooltip"])
        # Quadrant guides at x=0 and y=1.
        assert spec["layer"][0]["encoding"]["x"]["datum"] == 0
        assert spec["layer"][1]["encoding"]["y"]["datum"] == 1

    def test_volume_grouped_fold(self):
        spec = report_app._enhanced_volume_grouped_spec(_combined_df())
        assert spec["transform"][0]["fold"] == [
            "latest_volume",
            "avg_week_volume",
        ]
        assert spec["encoding"]["xOffset"]["field"] == "Measure"
        assert spec["encoding"]["x"]["sort"] is None

    def test_candlestick_spec(self):
        spec = report_app._enhanced_candlestick_spec(_history_df())
        # Two stacked panes: candles over volume bars, shared x axis.
        assert len(spec["vconcat"]) == 2
        assert spec["resolve"]["scale"]["x"] == "shared"
        price_layers = spec["vconcat"][0]["layer"]
        # Wick: rule spanning week_low -> week_high.
        wick = price_layers[0]
        assert wick["mark"]["type"] == "rule"
        assert wick["encoding"]["y"]["field"] == "week_low"
        assert wick["encoding"]["y2"]["field"] == "week_high"
        # Body: bar spanning week_open -> week_close, x = week_start.
        body = price_layers[1]
        assert body["mark"]["type"] == "bar"
        assert body["encoding"]["y"]["field"] == "week_open"
        assert body["encoding"]["y2"]["field"] == "week_close"
        assert body["encoding"]["x"]["field"] == "week_start"
        assert body["encoding"]["x"]["type"] == "temporal"
        # Up/down conditional color on wick, body and volume bars.
        cond = {
            "condition": {
                "test": "datum.week_open < datum.week_close",
                "value": report_app._WC2_CANDLE_UP,
            },
            "value": report_app._WC2_CANDLE_DOWN,
        }
        assert wick["encoding"]["color"] == cond
        assert body["encoding"]["color"] == cond
        volume = spec["vconcat"][1]
        assert volume["mark"]["type"] == "bar"
        assert volume["encoding"]["y"]["field"] == "week_volume"
        assert volume["encoding"]["color"] == cond


class TestBuildWeeklyHistorySql:
    def test_valid_ticker_sql(self):
        sql = report_app.build_weekly_history_sql("BRK.B", 30)
        assert "DATE_TRUNC('week'" in sql
        assert "LIMIT 30" in sql
        assert "Ticker = 'BRK.B'" in sql
        assert "FROM daily_close" in sql
        # OHLCV columns for the candlestick + volume detail chart.
        for col in ("week_open", "week_high", "week_low", "week_close", "week_volume"):
            assert col in sql

    @pytest.mark.parametrize(
        "ticker", ["bad ticker", "AAPL'; DROP", "", 123, None, "x" * 25]
    )
    def test_bad_ticker_raises(self, ticker):
        with pytest.raises(ValueError):
            report_app.build_weekly_history_sql(ticker)

    @pytest.mark.parametrize("weeks", [0, -5, "30", True])
    def test_bad_weeks_raise(self, weeks):
        with pytest.raises((ValueError, TypeError)):
            report_app.build_weekly_history_sql("AAPL", weeks)

    def test_as_of_bounds_history(self):
        sql = report_app.build_weekly_history_sql(
            "AAPL", as_of="2026-12-11"
        )
        assert "WHERE Ticker = 'AAPL' AND Date <= '2026-12-11'" in sql
        sql = report_app.build_weekly_history_sql("AAPL")
        assert "Date <=" not in sql

    def test_bad_as_of_raises(self):
        for bad in ("2026/12/11", "Dec 11", "'; DROP", 20261211):
            with pytest.raises(ValueError):
                report_app.build_weekly_history_sql("AAPL", as_of=bad)
            with pytest.raises(ValueError):
                report_app.build_weekly_combined_sql(as_of=bad)


class TestAsOfWeekSql:
    def test_week_list_sql(self):
        sql = report_app.build_week_list_sql()
        assert "MAX(Date) AS week_end" in sql
        assert "DATE_TRUNC('week', Date)" in sql
        assert "ORDER BY week_end DESC" in sql
        assert "LIMIT 260" in sql

    def test_as_of_bounds_combined_sql(self):
        sql = report_app.build_weekly_combined_sql(as_of="2026-12-11")
        assert "WHERE Date <= '2026-12-11'" in sql
        sql = report_app.build_weekly_combined_sql()
        assert "Date <=" not in sql

    def test_week_end_options(self):
        opts = report_app._week_end_options(_weeks_df())
        assert [str(d) for d in opts] == [
            "2026-12-18",
            "2026-12-11",
            "2026-12-04",
        ]
        assert report_app._week_end_options(None) == []
        assert report_app._week_end_options(pd.DataFrame({"x": [1]})) == []


class TestSelectedRowIndex:
    def test_selection_object(self):
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[2]))
        assert report_app._selected_row_index(sel, 4) == 2

    def test_no_selection_shapes(self):
        for sel in (
            None,
            _combined_df(),  # plain df return from fakes -> no selection
            SimpleNamespace(selection=SimpleNamespace(rows=[])),
            SimpleNamespace(other=1),
            "not-a-selection",
        ):
            assert report_app._selected_row_index(sel, 4) is None

    def test_stale_index_out_of_bounds(self):
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[9]))
        assert report_app._selected_row_index(sel, 4) is None


# ==================================================================
# Tab wiring
# ==================================================================


class TestTabWiring:
    def test_volume_tab_first_deep_dive_last_legacy_gone(self):
        src = inspect.getsource(report_app.main)
        volume = src.index('"Weekly Volume Acceleration/Deceleration"')
        daily_volume = src.index(
            '"Daily Volume Acceleration/Deceleration"'
        )
        top25 = src.index('"Daily — Top 25 by Dollar Volume"')
        deep_dive = src.index('"Deep Dive"')
        correlation = src.index('"Correlation"')
        assert volume < daily_volume < top25
        assert correlation < deep_dive  # Deep Dive still last
        assert src.index("_render_weekly_combined_enhanced_tab") > volume
        assert (
            src.index("_render_daily_combined_enhanced_tab") > daily_volume
        )
        # The three legacy weekly tabs are deleted (EWC-T3).
        assert "Weekly — Combined Regimes" not in src
        assert "Weekly — Acceleration" not in src
        assert "Weekly — Deceleration" not in src
        # Single st.tabs call — no multipage restructure.
        assert src.count("st.tabs(") == 1

    def test_legacy_weekly_symbols_removed(self):
        """git-grep-style pins: no legacy weekly symbols remain in the
        module (EWC-T3 deletion)."""
        src = inspect.getsource(report_app)
        for gone in (
            "_render_weekly_combined_tab",
            "_render_weekly_accel_tab",
            "_render_weekly_decel_tab",
            "build_weekly_accel_sql",
            "build_weekly_decel_sql",
            "WEEKLY_ACCEL_GUIDE",
            "WEEKLY_DECEL_GUIDE",
        ):
            assert gone not in src

    def test_about_section_moved_inside_tab(self):
        """The former top-level "About / How to read these reports"
        expander is no longer rendered in main() — it lives inside the
        shared Volume tab renderer combined with the guide."""
        main_src = inspect.getsource(report_app.main)
        assert "About / How to read these reports" not in main_src
        render_src = inspect.getsource(
            report_app._render_volume_combined_tab
        )
        assert 'st.expander("About / How to read these reports")' in render_src
        assert render_src.index("BASIC_GUIDE") < render_src.index(
            'g["guide"]'
        )
        # Both granularity guides are wired through _VOLUME_GRANS.
        assert report_app._VOLUME_GRANS["week"]["guide"] is (
            report_app.WEEKLY_COMBINED_GUIDE
        )
        assert report_app._VOLUME_GRANS["day"]["guide"] is (
            report_app.DAILY_COMBINED_GUIDE
        )

    def test_import_safety(self):
        """``import report_app`` must not pull in streamlit."""
        code = (
            "import sys; sys.path.insert(0, r'%s'); import report_app; "
            "assert 'streamlit' not in sys.modules" % SCRIPTS_DIR
        )
        subprocess.run([sys.executable, "-c", code], check=True)


# ==================================================================
# Renderer end-to-end (fake st + monkeypatched fetch)
# ==================================================================


class TestRenderEndToEnd:
    def test_happy_path_kpis_header_and_widgets(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _combined_df(), _history_df())
        st = _fake_st(selection=None)

        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )

        # Two fetches: the as-of week list, then the combined report.
        # No history query without a selection.
        assert len(calls) == 2
        assert "AS week_end" in calls[0]
        assert "week_rank" in calls[1]

        # Parameters expander rendered COLLAPSED.
        exp_calls = [
            c
            for c in st.expander.call_args_list
            if c.args and c.args[0] == "Parameters"
        ]
        assert exp_calls and exp_calls[0].kwargs.get("expanded") is False

        # Header caption: week-ending + lookback + liquidity context.
        header = _captions(st)[0]
        assert "Week Ending Dec 18, 2026" in header
        assert "Lookback 30W" in header
        assert "Liquidity Top 50" in header

        # KPI strip.
        metrics = _metrics(st)
        assert metrics["Total Screened"] == 4
        assert metrics["Regime Split"] == "1 StrAcc · 1 Acc · 1 StrDec · 1 Dec"
        assert metrics["Avg Pct Change"] == "+6.26%"
        assert metrics["Total $ Volume"] == "$19.68B"
        assert metrics["Top Performer"] == "ORCL (+23.96%)"

        # All widget keys use the wc2_ prefix — no wc_* collisions.
        keys = _widget_keys(st)
        assert "wc2_lookback" in keys
        assert keys and all(k.startswith("wc2_") for k in keys)

        # Exports registered.
        dl_keys = {
            c.kwargs["key"] for c in st.download_button.call_args_list
        }
        assert dl_keys == {"wc2_download", "wc2_csv_download"}

        # Copy-tickers in filtered order.
        code_calls = [c.args[0] for c in st.code.call_args_list]
        assert code_calls == ["ORCL,SHOP,XYZ,ABC"]

        # No selection -> empty-state caption, no history fetch.
        assert "Select a row to see detail." in _captions(st)

        # 4 charts rendered (rvol bar, donut, quadrant, grouped volume).
        assert st.vega_lite_chart.call_count == 4

        # "About / How to read these reports" expander renders
        # BASIC_GUIDE then WEEKLY_COMBINED_GUIDE.
        exp_labels = [c.args[0] for c in st.expander.call_args_list]
        assert "About / How to read these reports" in exp_labels
        md = [c.args[0] for c in st.markdown.call_args_list]
        assert report_app.BASIC_GUIDE in md
        assert report_app.WEEKLY_COMBINED_GUIDE in md
        assert md.index(report_app.BASIC_GUIDE) < md.index(
            report_app.WEEKLY_COMBINED_GUIDE
        )

    def test_strong_acceleration_callout_present(
        self, tmp_path, monkeypatch
    ):
        _patch_fetch(monkeypatch, _combined_df())
        st = _fake_st()
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        success = [str(c.args[0]) for c in st.success.call_args_list]
        assert len(success) == 1
        assert "ORCL" in success[0]
        assert "Strong Acceleration" in success[0]
        assert "2.89x" in success[0]
        assert "2.39x" in success[0]
        assert "+23.96%" in success[0]

    def test_callout_absent_without_strong_accel(
        self, tmp_path, monkeypatch
    ):
        df = _combined_df()
        df = df[df["volume_regime"] != "Strong Acceleration"].reset_index(
            drop=True
        )
        _patch_fetch(monkeypatch, df)
        st = _fake_st()
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        assert st.success.call_count == 0

    def test_selection_fetches_history_and_renders_sparkline(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _combined_df(), _history_df())
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[1]))  # SHOP
        st = _fake_st(selection=sel)

        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )

        # Exactly one extra fetch — SHOP's history.
        assert len(calls) == 3
        assert "Ticker = 'SHOP'" in calls[2]

        # Detail card shows ticker + regime.
        headings = [str(c.args[0]) for c in st.markdown.call_args_list]
        assert any("SHOP" in h and "Acceleration" in h for h in headings)

        # Candlestick chart rendered with weeks reversed to ASC order.
        candle = [
            c
            for c in st.vega_lite_chart.call_args_list
            if "vconcat" in c.args[1]
        ]
        assert len(candle) == 1
        hist_arg = candle[0].args[0]
        assert hist_arg["week_start"].is_monotonic_increasing

    def test_stale_selection_falls_back_to_empty_state(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _combined_df(), _history_df())
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[99]))
        st = _fake_st(selection=sel)
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        assert len(calls) == 2  # weeks + main; no history query
        assert "Select a row to see detail." in _captions(st)

    def test_history_failure_shows_caption_never_raises(
        self, tmp_path, monkeypatch
    ):
        def failing_fetch(st, sql, config):
            if "arg_max" in sql:
                return None
            return _combined_df()

        monkeypatch.setattr(
            report_app, "cached_fetch_dataframe", failing_fetch
        )
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[0]))
        st = _fake_st(selection=sel)
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        assert "No weekly history available." in _captions(st)

    def test_total_screened_counts_raw_when_filtered(
        self, tmp_path, monkeypatch
    ):
        _patch_fetch(monkeypatch, _combined_df())
        st = _fake_st(overrides={"wc2_regime_filter": ["Deceleration"]})
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        metrics = _metrics(st)
        # Raw universe is 4 even though only ABC matches the filter.
        assert metrics["Total Screened"] == 4
        assert metrics["Regime Split"] == "1 Dec"
        # Copy-tickers follows the FILTERED frame.
        assert [c.args[0] for c in st.code.call_args_list] == ["ABC"]

    def test_filtered_empty_info_and_early_return(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _combined_df(), _history_df())
        st = _fake_st(overrides={"wc2_search": "NOMATCH"})
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        infos = [str(c.args[0]) for c in st.info.call_args_list]
        assert "No tickers match the current filters." in infos
        # KPIs still rendered; table/charts/downloads skipped.
        assert _metrics(st)
        assert st.dataframe.call_count == 0
        assert st.vega_lite_chart.call_count == 0
        assert len(calls) == 2  # weeks + main; no history query

    def test_fetch_none_error_path(self, tmp_path, monkeypatch):
        _patch_fetch(monkeypatch, None)
        st = _fake_st()
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        errors = [str(c.args[0]) for c in st.error.call_args_list]
        assert any("Could not fetch report data" in e for e in errors)
        assert st.metric.call_count == 0

    def test_fetch_empty_df_info(self, tmp_path, monkeypatch):
        _patch_fetch(monkeypatch, pd.DataFrame({"Ticker": []}))
        st = _fake_st()
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        infos = [str(c.args[0]) for c in st.info.call_args_list]
        assert any("No rows matched" in i for i in infos)
        assert st.dataframe.call_count == 0

    def test_inversion_warning_and_params_in_sql(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _combined_df())
        st = _fake_st(
            overrides={
                "wc2_lookback": 20,
                "wc2_top_k": 25,
                "wc2_strong_accel": 1.0,  # inverted vs accel 1.8
                "wc2_accel": 1.8,
            }
        )
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        warnings = [str(c.args[0]) for c in st.warning.call_args_list]
        assert any("Inverted thresholds" in w for w in warnings)
        # Widget values flowed into the generated SQL (calls[0] is the
        # week-list query; the combined report SQL is the other call).
        main_sql = [c for c in calls if "week_rank" in c][0]
        assert "week_rank <= 20" in main_sql
        assert "dollar_rank <= 25" in main_sql

    def test_as_of_selectbox_defaults_to_latest_week(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _combined_df())
        st = _fake_st()
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        sb = [
            c
            for c in st.selectbox.call_args_list
            if c.kwargs.get("key") == "wc2_as_of_week"
        ]
        assert len(sb) == 1
        # Options are the SQL week_end dates, newest first.
        options = sb[0].args[1]
        assert [str(d) for d in options] == [
            "2026-12-18",
            "2026-12-11",
            "2026-12-04",
        ]
        # Displayed as yyyy/mm/dd.
        fmt = sb[0].kwargs["format_func"]
        assert fmt(options[0]) == "2026/12/18"
        # Default (newest week) leaves the report SQL unbounded.
        main_sql = [c for c in calls if "week_rank" in c][0]
        assert "Date <=" not in main_sql

    def test_as_of_selection_bounds_main_and_history_sql(
        self, tmp_path, monkeypatch
    ):
        import datetime as _dt

        calls = _patch_fetch(monkeypatch, _combined_df(), _history_df())
        sel = SimpleNamespace(selection=SimpleNamespace(rows=[0]))
        st = _fake_st(
            selection=sel,
            overrides={"wc2_as_of_week": _dt.date(2026, 12, 11)},
        )
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        main_sql = [c for c in calls if "week_rank" in c][0]
        assert "WHERE Date <= '2026-12-11'" in main_sql
        # The detail-card candle history is bounded the same way.
        hist_sql = [c for c in calls if "arg_max" in c][0]
        assert "AND Date <= '2026-12-11'" in hist_sql

    def test_weeks_fetch_failure_hides_selectbox(
        self, tmp_path, monkeypatch
    ):
        calls = _patch_fetch(monkeypatch, _combined_df(), weeks=None)
        st = _fake_st()
        report_app._render_weekly_combined_enhanced_tab(
            st, _config(tmp_path)
        )
        # No selectbox rendered; report still renders unbounded.
        assert st.selectbox.call_count == 0
        main_sql = [c for c in calls if "week_rank" in c][0]
        assert "Date <=" not in main_sql
        assert _metrics(st)
