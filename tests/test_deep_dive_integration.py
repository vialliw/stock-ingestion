"""Integration tests for the "Deep Dive" tab in ``scripts/report_app.py``
(LC-T3).

The tab wires the Lightweight Charts deep-dive stack end to end:
configured-universe controls -> ``src.deep_dive`` (SQL build / load /
indicators / payload) -> ``scripts/lightweight_deep_dive``
``render_deep_dive_chart``, with all data going through the app's shared
``cached_fetch_dataframe`` Flight-first / read-only-DuckDB path.

The Streamlit runtime is never started: ``_render_deep_dive_tab`` is
driven by a key-dispatching MagicMock ``st`` harness, and the component
renderer is monkeypatched to capture the payload (the component itself
is covered by ``tests/test_lightweight_deep_dive_component.py``).  One
test class runs the generated SQL against a real seeded DuckDB so the
load -> indicators -> payload pipeline is exercised end to end.
"""

from __future__ import annotations

import inspect
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import duckdb
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import lightweight_deep_dive
import report_app

from src import deep_dive
from src.config import PipelineConfig


# ------------------------------------------------------------------
# Fixtures / helpers.
# ------------------------------------------------------------------


def _config(tmp_path, tickers=("AAPL", "MSFT", "SPY")) -> PipelineConfig:
    """Config with a small configured universe and a tmp_path DB."""
    return PipelineConfig(
        database={
            "duckdb_dir": str(tmp_path),
            "duckdb_filename": "test.duckdb",
        },
        logging={"log_file": str(tmp_path / "logs" / "run.log")},
        ingestion={"tickers": list(tickers)},
    )


def _fake_st(
    *,
    symbol: str = "AAPL",
    timeframe: str = "daily",
    start: date = date(2023, 1, 2),
    end: date = date(2026, 1, 2),
    wma_fast_len: int = 4,
    wma_slow_len: int = 14,
    toggles: dict | None = None,
    session_state: dict | None = None,
) -> MagicMock:
    """Key-dispatching MagicMock ``st`` for ``_render_deep_dive_tab``.

    Every widget resolves its return value from the widget ``key`` so a
    test can override any single control; ``checkbox`` falls back to the
    ``value`` default the app passes (so unset toggles exercise the
    app's own defaults).  ``session_state`` is a real dict emulating
    Streamlit's keyed-widget state: the app may seed it from the prefs
    file and a widget returns the session value when present, else the
    override/default (LC-T5).
    """
    overrides = dict(toggles or {})
    session = session_state if session_state is not None else {}
    st = MagicMock()
    st.session_state = session
    # LC-T10 mechanical compat: columns may take a ratio list ([1, 2]).
    st.columns.side_effect = lambda spec: tuple(
        MagicMock()
        for _ in range(spec if isinstance(spec, int) else len(spec))
    )
    st.selectbox.side_effect = lambda label, **kw: session.get(
        kw["key"],
        {
            "dd_symbol": symbol,
            "dd_timeframe": timeframe,
        }[kw["key"]],
    )
    st.date_input.side_effect = lambda label, **kw: session.get(
        kw["key"],
        {
            "dd_start": start,
            "dd_end": end,
        }[kw["key"]],
    )
    st.number_input.side_effect = lambda label, **kw: session.get(
        kw["key"],
        {
            "dd_wma_fast_len": wma_fast_len,
            "dd_wma_slow_len": wma_slow_len,
        }[kw["key"]],
    )
    st.checkbox.side_effect = lambda label, **kw: session.get(
        kw["key"], overrides.get(kw["key"], kw.get("value", False))
    )
    st.button.return_value = False
    return st


@pytest.fixture(autouse=True)
def _isolated_prefs_path(tmp_path, monkeypatch):
    """Redirect the Deep Dive prefs file into tmp_path so tests never
    touch the real ``~/.stock_ingestion`` path (LC-T5)."""
    monkeypatch.setattr(
        report_app,
        "_DEEP_DIVE_PREFS_PATH",
        tmp_path / "prefs" / "deep_dive_prefs.json",
    )


def _ohlcv_frame(n: int = 60, ticker: str = "AAPL") -> pd.DataFrame:
    """Synthetic OHLCV frame matching the ``daily_close`` contract."""
    dates = pd.date_range("2025-01-06", periods=n, freq="B")
    close = [100.0 + float(i) for i in range(n)]
    return pd.DataFrame(
        {
            "Date": dates,
            "Ticker": [ticker] * n,
            "Open": [c - 0.5 for c in close],
            "High": [c + 1.0 for c in close],
            "Low": [c - 1.0 for c in close],
            "Close": close,
            "Volume": [1_000_000.0 + i for i in range(n)],
        }
    )


def _seed_daily_close(db_path: str, rows: list) -> None:
    """Create a ``daily_close`` table holding ``rows`` of
    (date_str, ticker, open, high, low, close, volume)."""
    conn = duckdb.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE daily_close (
                Date DATE NOT NULL,
                Ticker VARCHAR NOT NULL,
                Open DOUBLE,
                High DOUBLE,
                Low DOUBLE,
                "Close" DOUBLE,
                Volume DOUBLE,
                PRIMARY KEY (Date, Ticker)
            )
            """
        )
        conn.executemany(
            "INSERT INTO daily_close VALUES (?, ?, ?, ?, ?, ?, ?)", rows
        )
    finally:
        conn.close()


def _capture_renderer(monkeypatch):
    """Replace ``render_deep_dive_chart`` with a recorder; returns the
    list of (payload, kwargs) call records."""
    calls = []

    def fake_render(payload, **kwargs):
        calls.append((payload, kwargs))

    monkeypatch.setattr(
        lightweight_deep_dive, "render_deep_dive_chart", fake_render
    )
    return calls


# ------------------------------------------------------------------
# Import safety + tab wiring.
# ------------------------------------------------------------------


class TestImportSafetyAndWiring:
    def test_report_app_importable_without_streamlit(self):
        """Importing report_app in a fresh interpreter must not pull in
        streamlit — the Deep Dive wiring keeps the module import-safe."""
        code = (
            "import sys; sys.path.insert(0, 'scripts'); "
            "import report_app; "
            "assert 'streamlit' not in sys.modules, sys.modules.keys(); "
            "assert callable(report_app._render_deep_dive_tab); "
            "print('ok')"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stderr
        assert "ok" in proc.stdout

    def test_deep_dive_tab_label_and_wiring(self):
        """The exact "Deep Dive" label is a top-level tab inside the
        existing st.tabs call, dispatched to _render_deep_dive_tab."""
        src = inspect.getsource(report_app.main)
        assert '"Deep Dive"' in src
        # Last tab in the list — after "Correlation".
        assert src.index('"Correlation"') < src.index('"Deep Dive"')
        # Declared and rendered.
        assert "tab_deep_dive" in src
        render_pos = src.index("with tab_deep_dive")
        assert render_pos > src.index('"Deep Dive"')
        assert src.index("_render_deep_dive_tab(st, config)") > render_pos
        # No multipage restructure — still a single st.tabs call.
        assert "st.navigation" not in src
        assert "st.Page" not in src

    def test_renderer_signature(self):
        """_render_deep_dive_tab(st, config) — two-argument callable."""
        sig = inspect.signature(report_app._render_deep_dive_tab)
        assert list(sig.parameters) == ["st", "config"]


# ------------------------------------------------------------------
# Render path with a fake st + captured payload.
# ------------------------------------------------------------------


class TestRenderPath:
    def test_fetch_via_cached_path_and_payload_rendered(
        self, tmp_path, monkeypatch
    ):
        """Data goes through cached_fetch_dataframe (Flight-first
        contract); the src.deep_dive payload reaches the component."""
        seen_sql = []

        def fake_fetch(st, sql, config):
            seen_sql.append(sql)
            return _ohlcv_frame(ticker="MSFT")

        monkeypatch.setattr(
            report_app, "cached_fetch_dataframe", fake_fetch
        )
        calls = _capture_renderer(monkeypatch)
        config = _config(tmp_path)
        st = _fake_st(symbol="MSFT")

        report_app._render_deep_dive_tab(st, config)

        # LC-T9: the fundamentals panel's metadata fallback also goes
        # through cached_fetch_dataframe — exactly one of the queries
        # is the OHLCV chart fetch.
        ohlcv_sql = [s for s in seen_sql if "FROM daily_close" in s]
        assert len(ohlcv_sql) == 1
        assert all(
            "company_metadata" in s for s in seen_sql if s not in ohlcv_sql
        )
        assert "Ticker = 'MSFT'" in ohlcv_sql[0]
        # Daily path is a plain ASC select — no aggregation CTEs.
        assert "arg_min" not in ohlcv_sql[0]
        assert "ORDER BY Date ASC" in ohlcv_sql[0]

        assert len(calls) == 1
        payload, kwargs = calls[0]
        assert kwargs["height"] == report_app._DEEP_DIVE_CHART_HEIGHT
        assert report_app._DEEP_DIVE_CHART_HEIGHT >= 600
        assert payload["meta"]["symbol"] == "MSFT"
        assert payload["meta"]["timeframe"] == "daily"
        assert payload["meta"]["price_basis"] == "adjusted"
        assert payload["options"]["theme"] == "light"
        assert set(payload["toggles"]) == set(deep_dive.TOGGLE_KEYS)
        assert len(payload["series"]["candles"]) == 60
        # Strict-JSON serializable — the component contract.
        json.dumps(payload, allow_nan=False)

    def test_symbol_options_come_from_configured_universe(
        self, tmp_path, monkeypatch
    ):
        """The symbol selectbox options are config.ingestion.tickers
        exactly — the configured universe, not a hardcoded list."""
        monkeypatch.setattr(
            report_app,
            "cached_fetch_dataframe",
            lambda st, sql, config: _ohlcv_frame(),
        )
        _capture_renderer(monkeypatch)
        config = _config(tmp_path, tickers=("BRK.B", "VOO", "XYZ"))
        st = _fake_st(symbol="VOO")

        report_app._render_deep_dive_tab(st, config)

        symbol_call = next(
            c
            for c in st.selectbox.call_args_list
            if c.kwargs.get("key") == "dd_symbol"
        )
        assert list(symbol_call.kwargs["options"]) == ["BRK.B", "VOO", "XYZ"]

    def test_control_defaults(self, tmp_path, monkeypatch):
        """Contract defaults: daily timeframe, ~3-year window, WMA 4/14,
        six independent toggles."""
        monkeypatch.setattr(
            report_app,
            "cached_fetch_dataframe",
            lambda st, sql, config: _ohlcv_frame(),
        )
        _capture_renderer(monkeypatch)
        st = _fake_st()
        report_app._render_deep_dive_tab(st, _config(tmp_path))

        tf_call = next(
            c
            for c in st.selectbox.call_args_list
            if c.kwargs.get("key") == "dd_timeframe"
        )
        assert list(tf_call.kwargs["options"]) == [
            "daily",
            "weekly",
            "monthly",
        ]
        assert tf_call.kwargs["options"][tf_call.kwargs["index"]] == "daily"

        # Start/end default to the latest 3 years (within a few days
        # of tolerance for date arithmetic).
        start_call = next(
            c for c in st.date_input.call_args_list
            if c.kwargs.get("key") == "dd_start"
        )
        end_call = next(
            c for c in st.date_input.call_args_list
            if c.kwargs.get("key") == "dd_end"
        )
        start_default = start_call.kwargs["value"]
        end_default = end_call.kwargs["value"]
        assert end_default == date.today()
        span = (end_default - start_default).days
        assert 3 * 365 <= span <= 3 * 366 + 2

        wma_calls = {
            c.kwargs["key"]: c.kwargs["value"]
            for c in st.number_input.call_args_list
        }
        assert wma_calls["dd_wma_fast_len"] == 4
        assert wma_calls["dd_wma_slow_len"] == 14

        # Eight chart toggle checkboxes — one per contract key — plus
        # the LC-T9 fundamentals panel toggle (default on).
        toggle_keys = {
            c.kwargs["key"] for c in st.checkbox.call_args_list
        }
        assert toggle_keys == {
            "dd_show_wma_fast",
            "dd_show_wma_slow",
            "dd_show_ppo",
            "dd_show_bollinger",
            "dd_show_atr",
            "dd_show_volume_profile",
            "dd_show_willr",
            "dd_show_stoch",
            "dd_show_fundamentals",
        }
        fund_call = next(
            c
            for c in st.checkbox.call_args_list
            if c.kwargs.get("key") == "dd_show_fundamentals"
        )
        assert fund_call.args[0] == "Fundamentals"
        assert fund_call.kwargs["value"] is True

        # Controls live inside a collapsed expander (chart-first).
        expander_labels = [
            c.args[0] for c in st.expander.call_args_list
        ]
        assert any("Deep Dive" in str(lbl) for lbl in expander_labels)
        assert all(
            c.kwargs.get("expanded") is False
            for c in st.expander.call_args_list
        )

    def test_toggles_are_independent(self, tmp_path, monkeypatch):
        """Each toggle maps 1:1 to its payload key — enabling one does
        not drag others along."""
        monkeypatch.setattr(
            report_app,
            "cached_fetch_dataframe",
            lambda st, sql, config: _ohlcv_frame(),
        )
        calls = _capture_renderer(monkeypatch)
        st = _fake_st(
            toggles={
                "dd_show_wma_fast": False,
                "dd_show_ppo": True,
                "dd_show_volume_profile": False,
            }
        )
        report_app._render_deep_dive_tab(st, _config(tmp_path))

        payload, _ = calls[0]
        assert payload["toggles"] == {
            "wma_fast": False,
            "wma_slow": True,   # app default — untouched
            "ppo": True,
            "bollinger": False,
            "atr": False,
            "volume_profile": False,
            "willr": False,
            "stoch": False,
        }

    def test_wma_lengths_reach_indicators(self, tmp_path, monkeypatch):
        """User-defined WMA lengths (e.g. 5/9) actually parameterize
        add_indicators — the fast overlay differs from the 4-default."""
        monkeypatch.setattr(
            report_app,
            "cached_fetch_dataframe",
            lambda st, sql, config: _ohlcv_frame(),
        )
        calls = _capture_renderer(monkeypatch)
        st = _fake_st(wma_fast_len=5, wma_slow_len=9)
        report_app._render_deep_dive_tab(st, _config(tmp_path))

        payload, _ = calls[0]
        fast_pts = payload["series"]["wma_fast"]
        # A 5-length WMA has exactly n-4 finite points.
        assert len(fast_pts) == 60 - 4

    def test_weekly_and_monthly_sql_paths(self, tmp_path, monkeypatch):
        """Timeframe selectbox drives the aggregation branch in
        build_ohlcv_sql."""
        seen_sql = []
        monkeypatch.setattr(
            report_app,
            "cached_fetch_dataframe",
            lambda st, sql, config: seen_sql.append(sql)
            or _ohlcv_frame(),
        )
        _capture_renderer(monkeypatch)

        st = _fake_st(timeframe="weekly")
        report_app._render_deep_dive_tab(st, _config(tmp_path))
        # LC-T9 metadata-fallback queries also pass through here —
        # inspect the latest OHLCV (daily_close) query specifically.
        ohlcv_sql = [s for s in seen_sql if "FROM daily_close" in s]
        assert "date_trunc('week', Date)" in ohlcv_sql[-1]
        assert "arg_min(Open, Date)" in ohlcv_sql[-1]

        # Render 1 persisted dd_timeframe=weekly (LC-T5); an explicit
        # in-session session_state value always wins over the prefs file.
        st = _fake_st(
            timeframe="monthly",
            session_state={"dd_timeframe": "monthly"},
        )
        report_app._render_deep_dive_tab(st, _config(tmp_path))
        ohlcv_sql = [s for s in seen_sql if "FROM daily_close" in s]
        assert "last_day(Date)" in ohlcv_sql[-1]

    def test_empty_data_shows_info_not_exception(
        self, tmp_path, monkeypatch
    ):
        """Empty frame -> st.info, renderer never called."""
        monkeypatch.setattr(
            report_app,
            "cached_fetch_dataframe",
            lambda st, sql, config: pd.DataFrame(),
        )
        calls = _capture_renderer(monkeypatch)
        st = _fake_st()
        report_app._render_deep_dive_tab(st, _config(tmp_path))

        st.info.assert_called_once()
        assert "AAPL" in st.info.call_args.args[0]
        assert calls == []
        st.error.assert_not_called()

    def test_failed_fetch_shows_error(self, tmp_path, monkeypatch):
        """None from cached_fetch_dataframe (both paths down) ->
        st.error, renderer never called."""
        monkeypatch.setattr(
            report_app,
            "cached_fetch_dataframe",
            lambda st, sql, config: None,
        )
        calls = _capture_renderer(monkeypatch)
        st = _fake_st()
        report_app._render_deep_dive_tab(st, _config(tmp_path))

        st.error.assert_called_once()
        assert "Flight server" in st.error.call_args.args[0]
        assert calls == []
        st.info.assert_not_called()

    def test_inverted_dates_surface_error_not_raise(
        self, tmp_path, monkeypatch
    ):
        """start > end -> build_ohlcv_sql raises ValueError, caught and
        shown as st.error — the app never crashes on widget input."""
        fetch = MagicMock(return_value=_ohlcv_frame())
        monkeypatch.setattr(
            report_app, "cached_fetch_dataframe", fetch
        )
        calls = _capture_renderer(monkeypatch)
        st = _fake_st(start=date(2026, 1, 2), end=date(2023, 1, 2))
        report_app._render_deep_dive_tab(st, _config(tmp_path))

        st.error.assert_called_once()
        assert "Invalid Deep Dive parameters" in st.error.call_args.args[0]
        fetch.assert_not_called()  # rejected before touching the data path
        assert calls == []

    def test_empty_configured_universe_warns(self, tmp_path, monkeypatch):
        """An empty ingestion.tickers renders a warning and skips all
        widgets/fetches."""
        fetch = MagicMock()
        monkeypatch.setattr(
            report_app, "cached_fetch_dataframe", fetch
        )
        calls = _capture_renderer(monkeypatch)
        config = _config(tmp_path, tickers=())
        st = _fake_st()

        report_app._render_deep_dive_tab(st, config)

        st.warning.assert_called_once()
        assert "tickers" in st.warning.call_args.args[0]
        st.selectbox.assert_not_called()
        fetch.assert_not_called()
        assert calls == []

    def test_refresh_button_clears_cache(self, tmp_path, monkeypatch):
        """The Refresh button clears the shared st.cache_data wrapper,
        matching every other tab."""
        cached = MagicMock()
        monkeypatch.setattr(
            report_app, "_get_cached_fetch", lambda st: cached
        )
        monkeypatch.setattr(
            report_app,
            "cached_fetch_dataframe",
            lambda st, sql, config: _ohlcv_frame(),
        )
        _capture_renderer(monkeypatch)
        st = _fake_st()
        st.button.return_value = True

        report_app._render_deep_dive_tab(st, _config(tmp_path))
        cached.clear.assert_called_once()


# ------------------------------------------------------------------
# End-to-end against a real seeded DuckDB (read-only).
# ------------------------------------------------------------------


class TestRealDuckDBPipeline:
    """The generated SQL executes verbatim on a real ``daily_close``
    table and the full load -> indicators -> payload chain works."""

    @pytest.fixture()
    def seeded(self, tmp_path):
        """DuckDB with 60 business days each for AAPL and MSFT."""
        db_path = str(tmp_path / "test.duckdb")
        rows = []
        dates = pd.date_range("2025-01-06", periods=60, freq="B")
        for i, d in enumerate(dates):
            base = 100.0 + i
            rows.append(
                (
                    d.date().isoformat(),
                    "AAPL",
                    base - 0.5,
                    base + 1.0,
                    base - 1.0,
                    base,
                    1_000_000.0 + i,
                )
            )
            rows.append(
                (
                    d.date().isoformat(),
                    "MSFT",
                    base,
                    base + 2.0,
                    base - 2.0,
                    base + 0.25,
                    500_000.0,
                )
            )
        _seed_daily_close(db_path, rows)
        return db_path

    def _fetch_against(self, db_path):
        """Return a ``cached_fetch_dataframe`` stand-in that executes
        the SQL on the seeded DB through a READ-ONLY connection — the
        same no-writable-connection contract the app holds."""

        def fake_fetch(st, sql, config):
            conn = duckdb.connect(db_path, read_only=True)
            try:
                return conn.execute(sql).df()
            finally:
                conn.close()

        return fake_fetch

    def test_daily_pipeline_end_to_end(self, tmp_path, seeded, monkeypatch):
        monkeypatch.setattr(
            report_app, "cached_fetch_dataframe", self._fetch_against(seeded)
        )
        calls = _capture_renderer(monkeypatch)
        st = _fake_st(
            symbol="AAPL",
            start=date(2025, 1, 6),
            end=date(2025, 3, 28),
        )
        report_app._render_deep_dive_tab(st, _config(tmp_path))

        assert len(calls) == 1
        payload, _ = calls[0]
        meta = payload["meta"]
        assert meta["symbol"] == "AAPL"
        assert meta["timeframe"] == "daily"
        assert meta["bar_count"] == 60
        candles = payload["series"]["candles"]
        times = [c["time"] for c in candles]
        assert times == sorted(times) == sorted(set(times))
        # AAPL-only: MSFT rows never leak in.
        assert all(
            c["close"] != 0 for c in candles
        )
        # Indicators populated: WMA slow (14) -> 47 finite points;
        # ATR exists from the first bar.
        assert len(payload["series"]["wma_slow"]) == 60 - 13
        assert len(payload["series"]["atr"]) == 60
        # Strict-JSON safe.
        json.dumps(payload, allow_nan=False)

    def test_weekly_aggregation_row_count(
        self, tmp_path, seeded, monkeypatch
    ):
        monkeypatch.setattr(
            report_app, "cached_fetch_dataframe", self._fetch_against(seeded)
        )
        calls = _capture_renderer(monkeypatch)
        st = _fake_st(
            symbol="MSFT",
            timeframe="weekly",
            start=date(2025, 1, 6),
            end=date(2025, 3, 28),
        )
        report_app._render_deep_dive_tab(st, _config(tmp_path))

        payload, _ = calls[0]
        # Expected: distinct ISO weeks among the 60 seeded business days.
        dates = pd.date_range("2025-01-06", periods=60, freq="B")
        iso = dates.isocalendar()
        expected_weeks = len(
            set(zip(iso["year"].tolist(), iso["week"].tolist()))
        )
        assert payload["meta"]["bar_count"] == expected_weeks
        assert payload["meta"]["timeframe"] == "weekly"
        json.dumps(payload, allow_nan=False)

    def test_monthly_aggregation_row_count(
        self, tmp_path, seeded, monkeypatch
    ):
        monkeypatch.setattr(
            report_app, "cached_fetch_dataframe", self._fetch_against(seeded)
        )
        calls = _capture_renderer(monkeypatch)
        st = _fake_st(
            timeframe="monthly",
            start=date(2025, 1, 6),
            end=date(2025, 3, 28),
        )
        report_app._render_deep_dive_tab(st, _config(tmp_path))

        payload, _ = calls[0]
        # Jan/Feb/Mar 2025 -> 3 monthly bars.
        assert payload["meta"]["bar_count"] == 3
        assert payload["meta"]["timeframe"] == "monthly"

    def test_empty_table_window_info(self, tmp_path, seeded, monkeypatch):
        """A real query over a date window with no rows -> st.info."""
        monkeypatch.setattr(
            report_app, "cached_fetch_dataframe", self._fetch_against(seeded)
        )
        calls = _capture_renderer(monkeypatch)
        st = _fake_st(
            start=date(2030, 1, 1),
            end=date(2030, 6, 30),
        )
        report_app._render_deep_dive_tab(st, _config(tmp_path))

        st.info.assert_called_once()
        assert calls == []


# ------------------------------------------------------------------
# LC-T5 — Deep Dive control persistence across switches and restarts.
#
# Every control EXCEPT dd_symbol is mirrored to the JSON prefs file at
# report_app._DEEP_DIVE_PREFS_PATH (autouse-redirected to tmp_path):
# values are seeded into session_state BEFORE widgets are created (only
# when absent) and written back after the controls render.  Missing,
# corrupt or wrong-typed prefs fall back to the widget defaults and all
# IO errors are swallowed.
# ------------------------------------------------------------------


class TestDeepDivePrefs:
    def _prefs_path(self) -> Path:
        return Path(report_app._DEEP_DIVE_PREFS_PATH)

    def _render(self, tmp_path, monkeypatch, st):
        monkeypatch.setattr(
            report_app,
            "cached_fetch_dataframe",
            lambda st_, sql, config: _ohlcv_frame(),
        )
        calls = _capture_renderer(monkeypatch)
        report_app._render_deep_dive_tab(st, _config(tmp_path))
        return calls

    def test_prefs_round_trip_across_fresh_session(
        self, tmp_path, monkeypatch
    ):
        """Save on render 1; a fresh (empty) session_state on render 2 is
        seeded from the file so the widgets return the persisted values."""
        prefs_path = self._prefs_path()

        session1 = {}
        st1 = _fake_st(
            timeframe="weekly",
            wma_fast_len=7,
            toggles={"dd_show_ppo": True, "dd_show_willr": True},
            session_state=session1,
        )
        self._render(tmp_path, monkeypatch, st1)

        assert prefs_path.is_file()
        saved = json.loads(prefs_path.read_text(encoding="utf-8"))
        assert "dd_symbol" not in saved  # symbol is never persisted
        assert saved["dd_timeframe"] == "weekly"
        assert saved["dd_wma_fast_len"] == 7
        assert saved["dd_wma_slow_len"] == 14
        assert saved["dd_show_ppo"] is True
        assert saved["dd_show_willr"] is True
        assert saved["dd_show_stoch"] is False
        # Dates serialize as YYYY-MM-DD strings.
        assert saved["dd_start"] == "2023-01-02"
        assert saved["dd_end"] == "2026-01-02"

        # "Restart": brand-new session_state, stock _fake_st defaults.
        session2 = {}
        st2 = _fake_st(session_state=session2)
        calls = self._render(tmp_path, monkeypatch, st2)

        # Seed happened before widget creation.
        assert session2["dd_timeframe"] == "weekly"
        assert session2["dd_wma_fast_len"] == 7
        assert session2["dd_show_willr"] is True
        assert session2["dd_show_ppo"] is True
        assert session2["dd_start"] == date(2023, 1, 2)
        # ...so the rendered payload reflects the persisted settings.
        payload, _ = calls[0]
        assert payload["meta"]["timeframe"] == "weekly"
        assert payload["toggles"]["ppo"] is True
        assert payload["toggles"]["willr"] is True
        assert payload["toggles"]["stoch"] is False
        # wma_fast length 7 -> n-6 finite points (vs 60-3 for default 4).
        assert len(payload["series"]["wma_fast"]) == 60 - 6

    def test_corrupt_prefs_fall_back_to_defaults(
        self, tmp_path, monkeypatch
    ):
        prefs_path = self._prefs_path()
        prefs_path.parent.mkdir(parents=True, exist_ok=True)
        prefs_path.write_text("{corrupt not json", encoding="utf-8")

        session = {}
        calls = self._render(
            tmp_path, monkeypatch, _fake_st(session_state=session)
        )
        assert session == {}  # nothing seeded from a corrupt file
        payload, _ = calls[0]
        assert payload["meta"]["timeframe"] == "daily"
        assert payload["toggles"]["willr"] is False
        assert payload["toggles"]["stoch"] is False

    def test_wrong_typed_prefs_values_dropped(self, tmp_path, monkeypatch):
        prefs_path = self._prefs_path()
        prefs_path.parent.mkdir(parents=True, exist_ok=True)
        prefs_path.write_text(
            json.dumps(
                {
                    "dd_timeframe": "yearly",      # not a valid timeframe
                    "dd_start": "not-a-date",      # unparseable
                    "dd_end": "2026-02-30",        # not a real date
                    "dd_wma_fast_len": "seven",    # not numeric
                    "dd_wma_slow_len": 9,          # valid
                    "dd_show_willr": "yes",        # not a bool
                    "dd_show_stoch": True,         # valid
                    "dd_symbol": "MSFT",           # ignored key
                }
            ),
            encoding="utf-8",
        )

        session = {}
        calls = self._render(
            tmp_path, monkeypatch, _fake_st(session_state=session)
        )
        # Only the well-typed values were seeded.
        assert session == {
            "dd_wma_slow_len": 9,
            "dd_show_stoch": True,
        }
        payload, _ = calls[0]
        assert payload["meta"]["timeframe"] == "daily"
        assert payload["toggles"]["stoch"] is True
        assert payload["toggles"]["willr"] is False

    def test_missing_prefs_file_renders_defaults(
        self, tmp_path, monkeypatch
    ):
        assert not self._prefs_path().exists()
        session = {}
        calls = self._render(
            tmp_path, monkeypatch, _fake_st(session_state=session)
        )
        assert session == {}
        payload, _ = calls[0]
        assert payload["meta"]["timeframe"] == "daily"

    def test_willr_stoch_checkboxes_map_to_toggles(
        self, tmp_path, monkeypatch
    ):
        """dd_show_willr/dd_show_stoch map 1:1 into the toggles dict."""
        calls = self._render(
            tmp_path,
            monkeypatch,
            _fake_st(
                toggles={"dd_show_willr": True, "dd_show_stoch": True}
            ),
        )
        payload, _ = calls[0]
        assert payload["toggles"]["willr"] is True
        assert payload["toggles"]["stoch"] is True

    def test_new_checkbox_labels_and_defaults(self, tmp_path, monkeypatch):
        session = {}
        st = _fake_st(session_state=session)
        self._render(tmp_path, monkeypatch, st)
        by_key = {
            c.kwargs["key"]: c for c in st.checkbox.call_args_list
        }
        assert by_key["dd_show_willr"].args[0] == "Williams %R"
        assert by_key["dd_show_willr"].kwargs["value"] is False
        assert by_key["dd_show_stoch"].args[0] == "Slow Stochastic"
        assert by_key["dd_show_stoch"].kwargs["value"] is False

    def test_symbol_not_in_persisted_key_set(self):
        assert "dd_symbol" not in report_app._DEEP_DIVE_PREFS_KEYS
        assert "dd_show_willr" in report_app._DEEP_DIVE_PREFS_KEYS
        assert "dd_show_stoch" in report_app._DEEP_DIVE_PREFS_KEYS
