"""Tests for the Deep Dive fundamentals panel (LC-T9).

Fake-``st`` harness plus fake ``fetch_fn``/``metadata_fn`` only — no
real HTTP, no real DuckDB, no real streamlit runtime.  Follows the
LC-T3 key-dispatch fake-st pattern from
``tests/test_deep_dive_integration.py``.
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT))

import deep_dive_fundamentals as fund_client  # noqa: E402
import lightweight_deep_dive  # noqa: E402
import report_app  # noqa: E402

from src.config import PipelineConfig  # noqa: E402


# ------------------------------------------------------------------
# Fake st harness (recording + key-dispatching widgets + cache_data).
# ------------------------------------------------------------------


class _Ctx:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _FakeColumn:
    """Per-column fake from ``st.columns`` (LC-T10).

    Usable as a context manager (``with col: st.table(...)`` — the
    root fake attributes table calls made while the column is entered
    to this column) and directly (``col.table(...)`` / ``col.markdown``
    delegate to the root fake).  ``table_calls`` records this column's
    own ``st.table`` payloads in call order.
    """

    def __init__(self, root, group_index, index):
        self._root = root
        self.group_index = group_index
        self.index = index
        self.table_calls = []

    def __enter__(self):
        self._root._column_stack.append(self)
        return self

    def __exit__(self, *exc):
        stack = self._root._column_stack
        if stack and stack[-1] is self:
            stack.pop()
        elif self in stack:
            stack.remove(self)
        return False

    def markdown(self, text, **kw):
        self._root.markdown(text, **kw)

    def caption(self, text, **kw):
        self._root.caption(text, **kw)

    def info(self, text, **kw):
        self._root.info(text, **kw)

    def warning(self, text, **kw):
        self._root.warning(text, **kw)

    def error(self, text, **kw):
        self._root.error(text, **kw)

    def table(self, data, **kw):
        self._root._capture_table(data, column=self)

    def write(self, *args, **kw):
        self._root.write(*args, **kw)


class _FakeSt:
    """Recording stand-in for the parts of ``st`` the panel/tab use."""

    def __init__(self, *, symbol="AAPL", toggles=None, session_state=None):
        self.session_state = session_state if session_state is not None else {}
        self._symbol = symbol
        self._toggles = dict(toggles or {})
        self.events = []  # (kind, text) in call order
        self.markdown_calls = []
        self.caption_calls = []
        self.info_calls = []
        self.warning_calls = []
        self.error_calls = []
        self.metric_calls = []
        self.checkbox_calls = []  # (label, kwargs)
        self._cache_store = {}
        self.cache_decorator_kwargs = []
        # LC-T10 layout/table capture.
        self.table_calls = []  # {"group", "column", "data"} in call order
        self.column_groups = []  # tuple[_FakeColumn, ...] per columns() call
        self.columns_calls = []  # spec (int or list) per columns() call
        self.layout_calls = []  # ("container"|"expander"|"columns", detail)
        self._column_stack = []

    def _record(self, kind, text):
        text = str(text)
        self.events.append((kind, text))
        getattr(self, f"{kind}_calls").append(text)

    def text(self):
        return "\n".join(text for _, text in self.events)

    # -- output widgets ------------------------------------------------
    def markdown(self, text, **kw):
        self._record("markdown", text)

    def caption(self, text, **kw):
        self._record("caption", text)

    def info(self, text, **kw):
        self._record("info", text)

    def warning(self, text, **kw):
        self._record("warning", text)

    def error(self, text, **kw):
        self._record("error", text)

    def write(self, *args, **kw):
        self._record("markdown", " ".join(str(a) for a in args))

    def _capture_table(self, data, column=None, **kw):
        if column is None and self._column_stack:
            column = self._column_stack[-1]
        payload = copy.deepcopy(data)
        if column is not None:
            column.table_calls.append(payload)
            group, col_index = column.group_index, column.index
        else:
            group, col_index = None, None
        self.table_calls.append(
            {"group": group, "column": col_index, "data": payload}
        )
        self._record("markdown", str(data))

    def table(self, data, **kw):
        self._capture_table(data, **kw)

    def metric(self, label, value=None, **kw):
        self.metric_calls.append((label, value))
        self._record("markdown", f"{label}: {value}")

    # -- layout / widgets ----------------------------------------------
    def container(self, **kw):
        self.layout_calls.append(("container", None))
        return _Ctx()

    def expander(self, *args, **kw):
        label = args[0] if args else kw.get("label")
        self.layout_calls.append(("expander", label))
        return _Ctx()

    def columns(self, spec, **kw):
        count = (
            spec
            if isinstance(spec, int) and not isinstance(spec, bool)
            else len(spec)
        )
        group_index = len(self.column_groups)
        cols = tuple(
            _FakeColumn(self, group_index, i) for i in range(count)
        )
        self.column_groups.append(cols)
        self.columns_calls.append(spec)
        self.layout_calls.append(("columns", spec))
        return cols

    def selectbox(self, label, **kw):
        key = kw["key"]
        return self.session_state.get(
            key, {"dd_symbol": self._symbol, "dd_timeframe": "daily"}[key]
        )

    def date_input(self, label, **kw):
        return self.session_state.get(kw["key"], kw.get("value"))

    def number_input(self, label, **kw):
        return self.session_state.get(kw["key"], kw.get("value"))

    def checkbox(self, label, **kw):
        self.checkbox_calls.append((label, dict(kw)))
        return self.session_state.get(
            kw["key"], self._toggles.get(kw["key"], kw.get("value", False))
        )

    def button(self, *args, **kw):
        return False

    # -- st.cache_data stand-in (dict store, kwargs-decorator form) ----
    def cache_data(self, **kwargs):
        self.cache_decorator_kwargs.append(kwargs)
        store = self._cache_store

        def decorator(fn):
            def wrapper(*args):
                if args not in store:
                    store[args] = fn(*args)
                return store[args]

            def clear():
                store.clear()

            wrapper.clear = clear
            return wrapper

        return decorator


@pytest.fixture(autouse=True)
def _isolated_prefs_path(tmp_path, monkeypatch):
    """Redirect the Deep Dive prefs file into tmp_path (LC-T5)."""
    monkeypatch.setattr(
        report_app,
        "_DEEP_DIVE_PREFS_PATH",
        tmp_path / "prefs" / "deep_dive_prefs.json",
    )


@pytest.fixture
def _reset_fundamentals_cache():
    saved = report_app._CACHED_FUNDAMENTALS_FETCH
    report_app._CACHED_FUNDAMENTALS_FETCH = None
    yield
    report_app._CACHED_FUNDAMENTALS_FETCH = saved


# ------------------------------------------------------------------
# Fixtures / helpers.
# ------------------------------------------------------------------


def _panel_config(enabled=True):
    return PipelineConfig(
        fundamentals={
            "enabled": enabled,
            "base_url": "http://fund.test:9999",
            "timeout_seconds": 2.5,
        }
    )


def _tab_config(tmp_path, *, enabled=True):
    return PipelineConfig(
        database={
            "duckdb_dir": str(tmp_path),
            "duckdb_filename": "test.duckdb",
        },
        logging={"log_file": str(tmp_path / "logs" / "run.log")},
        ingestion={"tickers": ["AAPL", "MSFT"]},
        fundamentals={
            "enabled": enabled,
            "base_url": "http://fund.test:9999",
            "timeout_seconds": 2.5,
        },
    )


def _ok_profile():
    return {
        "ticker": "AAPL",
        "company_name": "ACME CORPORATION",
        "analysis_date": "2026-12-18",
        "methodology_version": "P2.0",
        "quality": {
            "overall_percentile": 99.73,
            "sector_percentile": 87.31,
            "sector_rank": 3,
            "sector_rank_n": 206,
            "industry_percentile": 100.0,
            "industry_rank": 1,
            "industry_rank_n": 49,
            "peer_percentile": 66.6,
            "peer_rank": 7,
            "peer_rank_n": 49,
            "quality_status": "EXCELLENT",
        },
        "classification": {
            "sector": "Technology SENTINEL_SECTOR",
            "industry": "Software SENTINEL_INDUSTRY",
            "peer_group": "Peer SENTINEL_PEER",
            "sector_benchmark_reliability": "INVALID",
            "industry_benchmark_reliability": "STRONG",
            "peer_benchmark_reliability": "LOW",
        },
        "factors": {
            "growth": 61.0,
            "profitability": 93.5,
            "cash_generation": None,
            "balance_sheet": 47.6,
            "shareholder_quality": 89.6,
            "stability": 93.9,
        },
        "momentum": {
            "fundamental_momentum": None,
            "quality_trend": "INSUFFICIENT_HISTORY",
            "quadrant": "INSUFFICIENT_HISTORY",
            "slope": None,
            "momentum_confidence": 0.0,
        },
        "risk": {
            "data_quality_score": 90.0,
            "risk_status": "NORMAL",
            "red_flags": ["HIGH_LEVERAGE"],
            "positive_flags": ["HIGH_PROFITABILITY", "BUYBACK"],
        },
        "valuation": {
            "status": "OK",
            "score": 82.0,
            "coverage": 1.0,
            "metric_count": 6,
            "market_cap": 80.5e9,
            "enterprise_value": 1.2e6,
            "metrics": {
                "pe_ttm": {
                    "value": 11.13,
                    "cheap_percentile": 91.18,
                    "reliability": "STRONG",
                },
                "ev_ebitda": {
                    "value": 9.5,
                    "cheap_percentile": 77.77,
                    "reliability": "INVALID",
                },
                "ev_sales": {
                    "value": 2.25,
                    "cheap_percentile": 55.5,
                    "reliability": "STRONG",
                },
                "p_fcf": {
                    "value": 18.0,
                    "cheap_percentile": 44.4,
                    "reliability": "STRONG",
                },
                "fcf_yield": {
                    "value": 0.045,
                    "cheap_percentile": 33.3,
                    "reliability": "STRONG",
                },
                "peg": {
                    "value": 1.4,
                    "cheap_percentile": 22.2,
                    "reliability": "STRONG",
                },
            },
        },
        "screens": {"matches": ["BEST_IN_CLASS"]},
        "explanation": {
            "why_good": "Strong profitability sentinel-good",
            "why_bad": "Moderate Growth sentinel-bad",
        },
        "reasons": [
            {"code": "HIGH_PROFITABILITY", "text": "sentinel-reason-pos", "kind": "positive"},
            {"code": "SLOW_GROWTH", "text": "sentinel-reason-neg", "kind": "negative"},
            {"code": "NOTE", "text": "sentinel-reason-neutral", "kind": "neutral"},
        ],
    }


def _ok_result(profile=None):
    return fund_client.FetchResult(
        fund_client.OK,
        profile=_ok_profile() if profile is None else profile,
        analysis_date="2026-12-18",
    )


class CountingFetch:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def __call__(self, ticker):
        self.calls.append(ticker)
        return self.result


def _render_panel(st, symbol="AAPL", fetch=None, metadata_fn=None, config=None):
    report_app._render_deep_dive_fundamentals(
        st,
        symbol,
        _panel_config() if config is None else config,
        CountingFetch(_ok_result()) if fetch is None else fetch,
        metadata_fn,
    )


def _panel_tables(st):
    """Section table payloads from a panel-direct render (LC-T10).

    Returns ``(factors, quality, valuation, risk, reasons)`` — the
    single ``st.table`` payload captured in row1 col0/col1/col2 and
    row2 col0/col1.  Indexes directly into the recorded column_groups,
    so a wrong column placement raises IndexError / fails equality.
    """
    row1 = st.column_groups[0]
    row2 = st.column_groups[1]
    return (
        row1[0].table_calls[0],
        row1[1].table_calls[0],
        row1[2].table_calls[0],
        row2[0].table_calls[0],
        row2[1].table_calls[0],
    )


# ------------------------------------------------------------------
# OK rendering.
# ------------------------------------------------------------------


class TestOkPanel:
    def test_header_caption_and_why_lines(self):
        st = _FakeSt()
        _render_panel(st)
        text = st.text()
        assert "ACME CORPORATION" in text
        assert "Technology SENTINEL_SECTOR" in text
        assert "Software SENTINEL_INDUSTRY" in text
        assert "Peer SENTINEL_PEER" in text
        assert "EXCELLENT" in text
        assert "As of 2026-12-18 · P2.0" in st.caption_calls
        assert "Strong profitability sentinel-good" in text
        assert "Moderate Growth sentinel-bad" in text

    def test_why_lines_skipped_when_blank_or_none_marker(self):
        profile = _ok_profile()
        profile["explanation"] = {"why_good": "(none)", "why_bad": "  "}
        st = _FakeSt()
        _render_panel(st, fetch=CountingFetch(_ok_result(profile)))
        assert "Why good" not in st.text()
        assert "Why bad" not in st.text()

    def test_factors_null_renders_na_never_zero(self):
        st = _FakeSt()
        _render_panel(st)
        factors, _, _, _, _ = _panel_tables(st)
        # Exact table cells, in the original factor order.
        assert factors == [
            {"Factor": "Growth", "Score": "61.0"},
            {"Factor": "Profitability", "Score": "93.5"},
            {"Factor": "Cash Generation", "Score": "N/A"},
            {"Factor": "Balance Sheet", "Score": "47.6"},
            {"Factor": "Shareholder Quality", "Score": "89.6"},
            {"Factor": "Stability", "Score": "93.9"},
        ]
        cash = next(r for r in factors if r["Factor"] == "Cash Generation")
        assert cash["Score"] == "N/A" and cash["Score"] != "0"

    def test_quality_cohorts_reliability_gated(self):
        st = _FakeSt()
        _render_panel(st)
        _, quality, _, _, _ = _panel_tables(st)
        # Exact table cells: Overall + STRONG industry shown with rank;
        # INVALID sector percentile/rank suppressed; LOW peer shown.
        assert quality == [
            {
                "Cohort": "Overall",
                "Percentile": "99.7",
                "Rank": "N/A",
                "Reliability": "N/A",
            },
            {
                "Cohort": "Sector",
                "Percentile": "N/A",
                "Rank": "N/A",
                "Reliability": "INVALID",
            },
            {
                "Cohort": "Industry",
                "Percentile": "100.0",
                "Rank": "#1 of 49",
                "Reliability": "STRONG",
            },
            {
                "Cohort": "Peer group",
                "Percentile": "66.6",
                "Rank": "#7 of 49",
                "Reliability": "LOW",
            },
        ]
        # Raw INVALID-sector numbers must not appear in any table cell.
        cells = str(quality)
        assert "87.3" not in cells and "87.31" not in cells
        assert "#3 of 206" not in cells
        # LOW peer: percentile shown WITH a caution caption.
        assert any("LOW" in c and "caution" in c for c in st.caption_calls)

    def test_valuation_money_cheaper_wording_and_invalid_metric(self):
        st = _FakeSt()
        _render_panel(st)
        _, _, valuation, _, _ = _panel_tables(st)
        text = st.text()
        # Summary markdown stays in the Valuation column above the table.
        assert "Score: 82.0" in text
        assert "Coverage: 100.0%" in text
        assert "$80.5B" in text and "$1.2M" in text
        assert "higher = cheaper" in text and "cheaper" in text
        # Exact table cells; header keeps the higher=cheaper wording.
        assert valuation == [
            {
                "Metric": "P/E (TTM)",
                "Value": "11.13",
                "Cheap % (higher=cheaper)": "91.2",
                "Reliability": "STRONG",
            },
            {
                "Metric": "EV/EBITDA",
                "Value": "9.5",
                "Cheap % (higher=cheaper)": "N/A",
                "Reliability": "INVALID",
            },
            {
                "Metric": "EV/Sales",
                "Value": "2.25",
                "Cheap % (higher=cheaper)": "55.5",
                "Reliability": "STRONG",
            },
            {
                "Metric": "P/FCF",
                "Value": "18",
                "Cheap % (higher=cheaper)": "44.4",
                "Reliability": "STRONG",
            },
            {
                "Metric": "FCF yield",
                "Value": "0.045",
                "Cheap % (higher=cheaper)": "33.3",
                "Reliability": "STRONG",
            },
            {
                "Metric": "PEG",
                "Value": "1.4",
                "Cheap % (higher=cheaper)": "22.2",
                "Reliability": "STRONG",
            },
        ]
        cheap_headers = [k for k in valuation[0] if "cheaper" in k.lower()]
        assert cheap_headers == ["Cheap % (higher=cheaper)"]
        assert "higher" in cheap_headers[0]
        # INVALID-reliability metric: cheap percentile suppressed.
        assert "77.8" not in str(valuation)

    def test_risk_reasons_screens_momentum(self):
        st = _FakeSt()
        _render_panel(st)
        _, _, _, risk, reasons = _panel_tables(st)
        text = st.text()
        # Exact Risk table cells.
        assert risk == [
            {"Item": "Risk status", "Value": "NORMAL"},
            {"Item": "Data quality score", "Value": "90.0"},
            {
                "Item": "Positive flags",
                "Value": "High Profitability, Buyback",
            },
            {"Item": "Red flags", "Value": "High Leverage"},
        ]
        # Reasons table rows keep order and carry their kind wording.
        assert reasons == [
            {"Kind": "positive", "Reason": "sentinel-reason-pos"},
            {"Kind": "negative", "Reason": "sentinel-reason-neg"},
            {"Kind": "neutral", "Reason": "sentinel-reason-neutral"},
        ]
        pos = [r["Reason"] for r in reasons].index("sentinel-reason-pos")
        neg = [r["Reason"] for r in reasons].index("sentinel-reason-neg")
        neu = [r["Reason"] for r in reasons].index("sentinel-reason-neutral")
        assert pos < neg < neu
        assert "BEST_IN_CLASS" in text
        # INSUFFICIENT_HISTORY momentum rendered neutrally in a caption.
        assert any("INSUFFICIENT_HISTORY" in c for c in st.caption_calls)


# ------------------------------------------------------------------
# LC-T10 layout order: container declaration + left-to-right tables.
# ------------------------------------------------------------------


class TestLayoutOrder:
    def test_container_declaration_order_chart_expander_fundamentals(
        self, tmp_path, monkeypatch
    ):
        st = _FakeSt(symbol="AAPL")
        _render_tab(
            tmp_path, monkeypatch, st, fetch_result=_ok_result()
        )
        layout = st.layout_calls
        container_idx = [
            i for i, (kind, _) in enumerate(layout) if kind == "container"
        ]
        expander_idx = [
            i
            for i, (kind, detail) in enumerate(layout)
            if kind == "expander" and "Deep Dive controls" in str(detail)
        ]
        assert len(container_idx) == 2
        assert len(expander_idx) == 1
        # chart_slot declared FIRST, fundamentals_slot AFTER expander.
        assert container_idx[0] < expander_idx[0] < container_idx[1]

    def test_tables_rendered_left_to_right(self):
        st = _FakeSt()
        _render_panel(st)
        # Row specs: st.columns(3) then st.columns([1, 2]).
        assert st.columns_calls == [3, [1, 2]]
        assert len(st.column_groups) == 2
        row1, row2 = st.column_groups
        assert len(row1) == 3 and len(row2) == 2
        # Row 1: Factors col0 | Quality col1 | Valuation col2.
        assert len(row1[0].table_calls) == 1
        assert len(row1[1].table_calls) == 1
        assert len(row1[2].table_calls) == 1
        assert row1[0].table_calls[0][0]["Factor"] == "Growth"
        assert row1[1].table_calls[0][0]["Cohort"] == "Overall"
        assert row1[2].table_calls[0][0]["Metric"] == "P/E (TTM)"
        # Row 2: Risk col0 | Reasons col1.
        assert len(row2[0].table_calls) == 1
        assert len(row2[1].table_calls) == 1
        assert row2[0].table_calls[0][0]["Item"] == "Risk status"
        assert row2[1].table_calls[0][0]["Kind"] == "positive"
        # Root capture agrees with per-column capture, in call order.
        assert [
            (t["group"], t["column"]) for t in st.table_calls
        ] == [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1)]


# ------------------------------------------------------------------
# Defensive behaviour + gates.
# ------------------------------------------------------------------


class TestDefensiveAndGates:
    def test_config_disabled_renders_nothing_and_never_fetches(self):
        st = _FakeSt()
        fetch = CountingFetch(_ok_result())
        _render_panel(st, fetch=fetch, config=_panel_config(enabled=False))
        assert fetch.calls == []
        assert st.events == []

    def test_ticker_change_fetch_gets_new_symbol(self):
        fetch = CountingFetch(_ok_result())
        _render_panel(_FakeSt(), symbol="AAPL", fetch=fetch)
        _render_panel(_FakeSt(), symbol="MSFT", fetch=fetch)
        assert fetch.calls == ["AAPL", "MSFT"]

    def test_missing_and_none_sections_render_na_without_raising(self):
        profile = {
            "ticker": "AAPL",
            "company_name": None,
            "quality": None,
            "classification": None,
            "factors": None,
            "explanation": None,
            "valuation": None,
            "risk": None,
            "momentum": None,
            "screens": None,
            "reasons": None,
        }
        st = _FakeSt()
        _render_panel(
            st,
            fetch=CountingFetch(
                fund_client.FetchResult(fund_client.OK, profile=profile)
            ),
        )
        text = st.text()
        assert "N/A" in text
        factors, quality, valuation, risk, reasons = _panel_tables(st)
        assert factors[0] == {"Factor": "Growth", "Score": "N/A"}
        assert all(row["Score"] == "N/A" for row in factors)
        assert quality[0]["Percentile"] == "N/A"
        assert all(row["Value"] == "N/A" for row in risk)
        assert reasons == [{"Kind": "N/A", "Reason": "N/A"}]
        assert all(
            row["Cheap % (higher=cheaper)"] == "N/A" for row in valuation
        )

    def test_empty_reasons_render_single_na_row(self):
        profile = _ok_profile()
        profile["reasons"] = []
        st = _FakeSt()
        _render_panel(st, fetch=CountingFetch(_ok_result(profile)))
        _, _, _, _, reasons = _panel_tables(st)
        assert reasons == [{"Kind": "N/A", "Reason": "N/A"}]

    def test_fetch_fn_raising_never_raises_panel(self):
        def boom(ticker):
            raise RuntimeError("kaboom")

        st = _FakeSt()
        report_app._render_deep_dive_fundamentals(
            st, "AAPL", _panel_config(), boom, lambda ticker: None
        )
        assert len(st.info_calls) + len(st.warning_calls) == 1
        assert "inconsistent snapshot" in st.text()


# ------------------------------------------------------------------
# Non-OK states + metadata fallback.
# ------------------------------------------------------------------


_NON_OK_CASES = [
    (fund_client.NOT_FOUND, "No fundamental ranking for AAPL"),
    (fund_client.UNAVAILABLE, "fundamentals snapshot rebuild in progress"),
    (
        fund_client.UNREACHABLE,
        "fundamentals service unreachable at http://fund.test:9999",
    ),
    (fund_client.UNSUPPORTED, "fundamentals API does not cover AAPL"),
    (fund_client.BAD_DATA, "fundamentals data unavailable (inconsistent snapshot)"),
]


@pytest.mark.parametrize("status,needle", _NON_OK_CASES)
def test_non_ok_status_renders_one_line_and_never_raises(status, needle):
    st = _FakeSt()
    fetch = CountingFetch(fund_client.FetchResult(status, detail="x"))
    report_app._render_deep_dive_fundamentals(
        st, "AAPL", _panel_config(), fetch, lambda ticker: None
    )
    assert fetch.calls == ["AAPL"]
    assert len(st.info_calls) + len(st.warning_calls) == 1
    assert needle in st.text()
    # LC-T10: non-OK statuses render no section tables.
    assert st.table_calls == []
    assert st.column_groups == []


def test_metadata_fallback_caption_precedes_non_ok_message():
    st = _FakeSt()
    fetch = CountingFetch(fund_client.FetchResult(fund_client.NOT_FOUND))
    row = {
        "company_name": "Local Co",
        "sector": "TechPic",
        "industry": "SoftPic",
        "quote_type": "EQUITY",
    }
    report_app._render_deep_dive_fundamentals(
        st, "AAPL", _panel_config(), fetch, lambda ticker: row
    )
    caption_idx = next(
        i for i, (kind, txt) in enumerate(st.events) if "Local metadata" in txt
    )
    info_idx = next(i for i, (kind, _) in enumerate(st.events) if kind == "info")
    assert caption_idx < info_idx
    caption_text = st.events[caption_idx][1]
    assert "Local Co" in caption_text and "TechPic" in caption_text


def test_metadata_absent_when_no_row():
    st = _FakeSt()
    fetch = CountingFetch(fund_client.FetchResult(fund_client.NOT_FOUND))
    report_app._render_deep_dive_fundamentals(
        st, "AAPL", _panel_config(), fetch, lambda ticker: None
    )
    assert "Local metadata" not in st.text()
    assert len(st.info_calls) == 1


def test_metadata_fn_raising_is_swallowed():
    def boom(ticker):
        raise RuntimeError("db down")

    st = _FakeSt()
    fetch = CountingFetch(fund_client.FetchResult(fund_client.NOT_FOUND))
    report_app._render_deep_dive_fundamentals(st, "AAPL", _panel_config(), fetch, boom)
    assert "Local metadata" not in st.text()
    assert len(st.info_calls) == 1


# ------------------------------------------------------------------
# Production cache wrapper semantics (errors never cached).
# ------------------------------------------------------------------


class TestProductionCache:
    def test_ok_result_fetched_once_and_keyed(
        self, monkeypatch, _reset_fundamentals_cache
    ):
        calls = []

        def fake_fetch(ticker, base_url=None, timeout=None):
            calls.append((ticker, base_url, timeout))
            return fund_client.FetchResult(
                fund_client.OK, profile={"ticker": ticker}, analysis_date="2026-12-18"
            )

        monkeypatch.setattr(fund_client, "fetch_fundamentals", fake_fetch)
        st = _FakeSt()
        fetch_fn = report_app._production_fundamentals_fetch_fn(st, _panel_config())
        first = fetch_fn("AAPL")
        second = fetch_fn("AAPL")
        assert first.status == fund_client.OK and second.status == fund_client.OK
        assert len(calls) == 1
        fetch_fn("MSFT")
        assert [c[0] for c in calls] == ["AAPL", "MSFT"]
        assert calls[0][1] == "http://fund.test:9999" and calls[0][2] == 2.5

    def test_unavailable_result_fetched_twice_errors_not_cached(
        self, monkeypatch, _reset_fundamentals_cache
    ):
        calls = []

        def fake_fetch(ticker, base_url=None, timeout=None):
            calls.append(ticker)
            return fund_client.FetchResult(
                fund_client.UNAVAILABLE, detail="HTTP 503 (Retry-After: 120)"
            )

        monkeypatch.setattr(fund_client, "fetch_fundamentals", fake_fetch)
        st = _FakeSt()
        fetch_fn = report_app._production_fundamentals_fetch_fn(st, _panel_config())
        assert fetch_fn("AAPL").status == fund_client.UNAVAILABLE
        assert fetch_fn("AAPL").status == fund_client.UNAVAILABLE
        assert calls == ["AAPL", "AAPL"]


# ------------------------------------------------------------------
# Production metadata_fn (SQL validation + row extraction).
# ------------------------------------------------------------------


class TestProductionMetadata:
    def test_valid_ticker_returns_row_and_queries_company_metadata(self, monkeypatch):
        seen = []

        def fake_cdf(st, sql, config):
            seen.append(sql)
            return pd.DataFrame(
                [
                    {
                        "company_name": "Local Co",
                        "sector": "Tech",
                        "industry": "Soft",
                        "quote_type": "EQUITY",
                    }
                ]
            )

        monkeypatch.setattr(report_app, "cached_fetch_dataframe", fake_cdf)
        fn = report_app._production_fundamentals_metadata_fn(_FakeSt(), _panel_config())
        assert fn("AAPL") == {
            "company_name": "Local Co",
            "sector": "Tech",
            "industry": "Soft",
            "quote_type": "EQUITY",
        }
        assert "FROM company_metadata" in seen[0]
        assert "ticker = 'AAPL'" in seen[0]

    @pytest.mark.parametrize(
        "bad", ["aapl", "AA PL", "AAPL'; DROP TABLE x", "", "A" * 21, None, 123]
    )
    def test_invalid_symbol_never_queries(self, monkeypatch, bad):
        seen = []
        monkeypatch.setattr(
            report_app,
            "cached_fetch_dataframe",
            lambda st, sql, config: seen.append(sql),
        )
        fn = report_app._production_fundamentals_metadata_fn(_FakeSt(), _panel_config())
        assert fn(bad) is None
        assert seen == []

    def test_query_error_and_empty_frame_return_none(self, monkeypatch):
        def boom(st, sql, config):
            raise RuntimeError("no such table")

        monkeypatch.setattr(report_app, "cached_fetch_dataframe", boom)
        fn = report_app._production_fundamentals_metadata_fn(_FakeSt(), _panel_config())
        assert fn("AAPL") is None

        monkeypatch.setattr(
            report_app,
            "cached_fetch_dataframe",
            lambda st, sql, config: pd.DataFrame(
                columns=["company_name", "sector", "industry", "quote_type"]
            ),
        )
        assert fn("AAPL") is None


# ------------------------------------------------------------------
# _render_deep_dive_tab end-to-end with fakes.
# ------------------------------------------------------------------


def _ohlcv_frame(n=60, ticker="AAPL"):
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


def _render_tab(tmp_path, monkeypatch, st, *, fetch_result, config=None):
    monkeypatch.setattr(
        report_app,
        "cached_fetch_dataframe",
        lambda st_, sql, cfg: _ohlcv_frame(),
    )
    chart_calls = []
    monkeypatch.setattr(
        lightweight_deep_dive,
        "render_deep_dive_chart",
        lambda payload, **kw: chart_calls.append((payload, kw)),
    )
    fetch = CountingFetch(fetch_result)
    monkeypatch.setattr(
        report_app,
        "_production_fundamentals_fetch_fn",
        lambda st_, cfg: fetch,
    )
    monkeypatch.setattr(
        report_app,
        "_production_fundamentals_metadata_fn",
        lambda st_, cfg: (lambda ticker: None),
    )
    report_app._render_deep_dive_tab(st, config or _tab_config(tmp_path))
    return chart_calls, fetch


class TestTabIntegration:
    def test_chart_still_renders_when_fundamentals_fail(self, tmp_path, monkeypatch):
        st = _FakeSt(symbol="AAPL")
        calls, fetch = _render_tab(
            tmp_path,
            monkeypatch,
            st,
            fetch_result=fund_client.FetchResult(fund_client.UNAVAILABLE),
        )
        assert len(calls) == 1  # chart rendered despite the 503
        assert fetch.calls == ["AAPL"]  # panel follows the displayed ticker
        assert "fundamentals snapshot rebuild in progress" in st.text()
        assert st.error_calls == []

    def test_chart_and_panel_render_on_ok(self, tmp_path, monkeypatch):
        st = _FakeSt(symbol="MSFT")
        calls, fetch = _render_tab(
            tmp_path, monkeypatch, st, fetch_result=_ok_result()
        )
        assert len(calls) == 1
        assert fetch.calls == ["MSFT"]
        assert "ACME CORPORATION" in st.text()

    def test_toggle_off_never_fetches(self, tmp_path, monkeypatch):
        st = _FakeSt(toggles={"dd_show_fundamentals": False})
        calls, fetch = _render_tab(
            tmp_path, monkeypatch, st, fetch_result=_ok_result()
        )
        assert len(calls) == 1
        assert fetch.calls == []

    def test_config_disabled_never_fetches(self, tmp_path, monkeypatch):
        st = _FakeSt()
        calls, fetch = _render_tab(
            tmp_path,
            monkeypatch,
            st,
            fetch_result=_ok_result(),
            config=_tab_config(tmp_path, enabled=False),
        )
        assert len(calls) == 1
        assert fetch.calls == []

    def test_fundamentals_checkbox_default_true(self, tmp_path, monkeypatch):
        st = _FakeSt()
        _render_tab(tmp_path, monkeypatch, st, fetch_result=_ok_result())
        by_label = {label: kw for label, kw in st.checkbox_calls}
        assert by_label["Fundamentals"]["key"] == "dd_show_fundamentals"
        assert by_label["Fundamentals"]["value"] is True


# ------------------------------------------------------------------
# Prefs: key present, symbol excluded, save/restore round-trip.
# ------------------------------------------------------------------


class TestPrefs:
    def test_pref_keys_include_fundamentals_exclude_symbol(self):
        assert "dd_show_fundamentals" in report_app._DEEP_DIVE_PREFS_KEYS
        assert "dd_symbol" not in report_app._DEEP_DIVE_PREFS_KEYS

    def test_save_load_round_trip_filters_symbol(self):
        report_app._save_deep_dive_prefs(
            {"dd_show_fundamentals": False, "dd_symbol": "MSFT"}
        )
        loaded = report_app._load_deep_dive_prefs()
        assert loaded == {"dd_show_fundamentals": False}

    def test_tab_render_persists_and_restores_fundamentals_toggle(
        self, tmp_path, monkeypatch
    ):
        prefs_path = Path(report_app._DEEP_DIVE_PREFS_PATH)
        st1 = _FakeSt(toggles={"dd_show_fundamentals": False})
        _render_tab(tmp_path, monkeypatch, st1, fetch_result=_ok_result())
        saved = json.loads(prefs_path.read_text(encoding="utf-8"))
        assert saved["dd_show_fundamentals"] is False
        assert "dd_symbol" not in saved

        # Fresh session: seeded from file, so no fundamentals fetch.
        session2 = {}
        st2 = _FakeSt(session_state=session2)
        _, fetch2 = _render_tab(
            tmp_path, monkeypatch, st2, fetch_result=_ok_result()
        )
        assert session2["dd_show_fundamentals"] is False
        assert fetch2.calls == []


# ------------------------------------------------------------------
# Import safety (LC-T9-AC2 mirror).
# ------------------------------------------------------------------


def test_report_app_importable_without_streamlit():
    code = (
        "import sys; sys.path.insert(0, 'scripts'); "
        "import report_app; "
        "assert 'streamlit' not in sys.modules, sys.modules.keys(); "
        "assert callable(report_app._render_deep_dive_fundamentals); "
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
