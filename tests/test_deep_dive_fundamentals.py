"""Tests for the fundamentals API client (LC-T8).

Fake session/response objects ONLY — no real HTTP, no network.
"""

import math
import sys
from pathlib import Path

import pytest
import requests
from pydantic import ValidationError

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT))

import deep_dive_fundamentals as df  # noqa: E402

from src.config import FundamentalsConfig, PipelineConfig  # noqa: E402


class FakeResponse:
    def __init__(self, status_code=200, body=None, headers=None, json_exc=None):
        self.status_code = status_code
        self.headers = headers or {}
        self._body = body
        self._json_exc = json_exc

    def json(self):
        if self._json_exc is not None:
            raise self._json_exc
        return self._body


class FakeSession:
    def __init__(self, response=None, exc=None):
        self.response = response
        self.exc = exc
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        if self.exc is not None:
            raise self.exc
        return self.response


def _ok_session(body=None, headers=None):
    if body is None:
        body = {"ticker": "AAPL", "analysis_date": "2026-12-18"}
    return FakeSession(FakeResponse(200, body=body, headers=headers))


# ---------------------------------------------------------------------------
# Module surface
# ---------------------------------------------------------------------------

def test_status_constants_and_ticker_re():
    assert (df.OK, df.NOT_FOUND, df.UNAVAILABLE) == ("OK", "NOT_FOUND", "UNAVAILABLE")
    assert (df.UNREACHABLE, df.UNSUPPORTED, df.BAD_DATA) == (
        "UNREACHABLE",
        "UNSUPPORTED",
        "BAD_DATA",
    )
    assert df.DEFAULT_BASE_URL == "http://127.0.0.1:8000"
    assert df.TICKER_RE.fullmatch("BRK-B")
    assert df.TICKER_RE.fullmatch("BF.A")
    assert not df.TICKER_RE.fullmatch("^GSPC")
    assert not df.TICKER_RE.fullmatch("A" * 13)


def test_module_imports_without_streamlit():
    source = Path(df.__file__).read_text(encoding="utf-8")
    assert "import streamlit" not in source
    assert "from streamlit" not in source


# ---------------------------------------------------------------------------
# fetch_fundamentals
# ---------------------------------------------------------------------------

def test_happy_path_profile_and_analysis_date_from_body():
    body = {"ticker": "AAPL", "analysis_date": "2026-12-18", "quality": {"score": 1}}
    session = _ok_session(body)
    result = df.fetch_fundamentals("AAPL", session=session)
    assert result.status == df.OK
    assert result.profile is body
    assert result.analysis_date == "2026-12-18"
    assert len(session.calls) == 1
    assert session.calls[0]["url"] == (
        "http://127.0.0.1:8000/api/v1/fundamentals/AAPL"
    )
    assert session.calls[0]["params"] is None
    assert session.calls[0]["timeout"] == 3.0


def test_analysis_date_falls_back_to_header():
    body = {"ticker": "AAPL"}
    session = _ok_session(body, headers={"X-Analysis-Date": "2026-12-17"})
    result = df.fetch_fundamentals("AAPL", session=session)
    assert result.status == df.OK
    assert result.analysis_date == "2026-12-17"


def test_body_analysis_date_wins_over_header():
    body = {"ticker": "AAPL", "analysis_date": "2026-12-18"}
    session = _ok_session(body, headers={"X-Analysis-Date": "2026-12-01"})
    assert df.fetch_fundamentals("AAPL", session=session).analysis_date == "2026-12-18"


def test_date_param_and_timeout_passed_through():
    session = _ok_session()
    result = df.fetch_fundamentals(
        "AAPL", date="2026-12-01", timeout=7.5, session=session
    )
    assert result.status == df.OK
    assert session.calls[0]["params"] == {"date": "2026-12-01"}
    assert session.calls[0]["timeout"] == 7.5


def test_lowercase_ticker_uppercased_in_url():
    session = _ok_session()
    result = df.fetch_fundamentals("aapl", session=session)
    assert result.status == df.OK
    assert session.calls[0]["url"].endswith("/fundamentals/AAPL")


def test_brk_b_accepted():
    session = _ok_session({"ticker": "BRK-B", "analysis_date": "2026-12-18"})
    result = df.fetch_fundamentals("BRK-B", session=session)
    assert result.status == df.OK
    assert session.calls[0]["url"].endswith("/fundamentals/BRK-B")


def test_whitespace_ticker_stripped_and_uppercased():
    session = _ok_session({"ticker": "BRK-B"})
    result = df.fetch_fundamentals("  brk-b ", session=session)
    assert result.status == df.OK
    assert session.calls[0]["url"].endswith("/fundamentals/BRK-B")


@pytest.mark.parametrize("ticker", ["^GSPC", "", "   ", "A" * 13, "AA PL", None, 123])
def test_unsupported_ticker_makes_no_request(ticker):
    session = _ok_session()
    result = df.fetch_fundamentals(ticker, session=session)
    assert result.status == df.UNSUPPORTED
    assert result.profile is None
    assert session.calls == []


def test_base_url_trailing_slash_not_doubled():
    session = _ok_session()
    df.fetch_fundamentals("AAPL", base_url="http://example.test:9/", session=session)
    assert session.calls[0]["url"] == "http://example.test:9/api/v1/fundamentals/AAPL"


@pytest.mark.parametrize(
    "status_code,expected",
    [(404, df.NOT_FOUND), (422, df.UNSUPPORTED), (500, df.BAD_DATA), (502, df.BAD_DATA)],
)
def test_http_error_status_mapping(status_code, expected):
    session = FakeSession(FakeResponse(status_code, body={"detail": "x"}))
    result = df.fetch_fundamentals("AAPL", session=session)
    assert result.status == expected
    assert result.profile is None
    assert len(session.calls) == 1


def test_503_unavailable_captures_retry_after():
    session = FakeSession(
        FakeResponse(503, headers={"Retry-After": "120"})
    )
    result = df.fetch_fundamentals("AAPL", session=session)
    assert result.status == df.UNAVAILABLE
    assert "120" in result.detail


def test_malformed_json_is_bad_data():
    session = FakeSession(FakeResponse(200, json_exc=ValueError("not json")))
    result = df.fetch_fundamentals("AAPL", session=session)
    assert result.status == df.BAD_DATA
    assert result.profile is None


@pytest.mark.parametrize("body", [["x"], "text", 42])
def test_non_dict_json_is_bad_data(body):
    session = FakeSession(FakeResponse(200, body=body))
    result = df.fetch_fundamentals("AAPL", session=session)
    assert result.status == df.BAD_DATA


def test_missing_ticker_is_bad_data():
    session = FakeSession(FakeResponse(200, body={"analysis_date": "2026-12-18"}))
    result = df.fetch_fundamentals("AAPL", session=session)
    assert result.status == df.BAD_DATA


@pytest.mark.parametrize(
    "exc",
    [
        requests.ConnectionError("down"),
        requests.Timeout("slow"),
        requests.ConnectTimeout("cannot connect"),
    ],
)
def test_transport_exceptions_are_unreachable_and_never_raise(exc):
    session = FakeSession(exc=exc)
    result = df.fetch_fundamentals("AAPL", session=session)
    assert result.status == df.UNREACHABLE
    assert result.profile is None
    assert len(session.calls) == 1


def test_default_transport_uses_requests_get(monkeypatch):
    captured = {}

    def fake_get(url, params=None, timeout=None):
        captured.update(url=url, params=params, timeout=timeout)
        return FakeResponse(200, body={"ticker": "AAPL", "analysis_date": "2026-12-18"})

    monkeypatch.setattr(df.requests, "get", fake_get)
    result = df.fetch_fundamentals("AAPL")
    assert result.status == df.OK
    assert captured["url"].endswith("/fundamentals/AAPL")
    assert captured["timeout"] == 3.0


# ---------------------------------------------------------------------------
# fetch_fundamental_dates
# ---------------------------------------------------------------------------

def test_dates_happy_path():
    body = {"ticker": "AAPL", "dates": ["2026-12-17", "2026-12-18"]}
    session = FakeSession(FakeResponse(200, body=body))
    result = df.fetch_fundamental_dates("AAPL", timeout=5.0, session=session)
    assert result.status == df.OK
    assert result.profile == {"dates": ["2026-12-17", "2026-12-18"]}
    assert session.calls[0]["url"].endswith("/fundamentals/AAPL/dates")
    assert session.calls[0]["timeout"] == 5.0


def test_dates_empty_list_is_ok_not_error():
    session = FakeSession(FakeResponse(200, body={"ticker": "ZZZZ", "dates": []}))
    result = df.fetch_fundamental_dates("ZZZZ", session=session)
    assert result.status == df.OK
    assert result.profile == {"dates": []}


@pytest.mark.parametrize(
    "body", [{"ticker": "AAPL"}, {"ticker": "AAPL", "dates": "2026-12-18"}, ["2026-12-18"]]
)
def test_dates_missing_or_non_list_is_bad_data(body):
    session = FakeSession(FakeResponse(200, body=body))
    result = df.fetch_fundamental_dates("AAPL", session=session)
    assert result.status == df.BAD_DATA


def test_dates_malformed_json_is_bad_data():
    session = FakeSession(FakeResponse(200, json_exc=ValueError("bad")))
    assert df.fetch_fundamental_dates("AAPL", session=session).status == df.BAD_DATA


@pytest.mark.parametrize(
    "status_code,expected",
    [(404, df.NOT_FOUND), (422, df.UNSUPPORTED), (503, df.UNAVAILABLE), (500, df.BAD_DATA)],
)
def test_dates_error_status_mapping(status_code, expected):
    session = FakeSession(
        FakeResponse(status_code, headers={"Retry-After": "30"} if status_code == 503 else {})
    )
    result = df.fetch_fundamental_dates("AAPL", session=session)
    assert result.status == expected
    if status_code == 503:
        assert "30" in result.detail


def test_dates_transport_error_is_unreachable():
    session = FakeSession(exc=requests.ConnectionError("down"))
    result = df.fetch_fundamental_dates("AAPL", session=session)
    assert result.status == df.UNREACHABLE


def test_dates_unsupported_ticker_makes_no_request():
    session = FakeSession(FakeResponse(200, body={"dates": []}))
    result = df.fetch_fundamental_dates("^GSPC", session=session)
    assert result.status == df.UNSUPPORTED
    assert session.calls == []


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "value,expected",
    [
        (99.7, "99.7"),
        (99.74, "99.7"),
        (0, "0.0"),
        (100, "100.0"),
        (None, "N/A"),
        (math.nan, "N/A"),
        (math.inf, "N/A"),
        (-math.inf, "N/A"),
        ("abc", "N/A"),
        (True, "N/A"),
    ],
)
def test_format_percentile(value, expected):
    assert df.format_percentile(value) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (80.5e9, "$80.5B"),
        (1.2e6, "$1.2M"),
        (300_000, "$300K"),
        (500, "$500"),
        (0, "$0"),
        (-80.5e9, "-$80.5B"),
        (-1.2e6, "-$1.2M"),
        (-300_000, "-$300K"),
        (None, "N/A"),
        (math.nan, "N/A"),
        (math.inf, "N/A"),
        (-math.inf, "N/A"),
        ("abc", "N/A"),
        (False, "N/A"),
    ],
)
def test_format_money(value, expected):
    assert df.format_money(value) == expected


@pytest.mark.parametrize(
    "rank,total,expected",
    [
        (3, 206, "#3 of 206"),
        (3.0, 206.0, "#3 of 206"),
        (1, 1, "#1 of 1"),
        (None, 206, "N/A"),
        (3, None, "N/A"),
        (0, 206, "N/A"),
        (3, 0, "N/A"),
        (-1, 206, "N/A"),
        (math.nan, 206, "N/A"),
        (3, math.inf, "N/A"),
        (True, 206, "N/A"),
        (3.5, 206, "N/A"),
    ],
)
def test_format_rank(rank, total, expected):
    assert df.format_rank(rank, total) == expected


@pytest.mark.parametrize(
    "code,expected",
    [
        ("HIGH_PROFITABILITY", "High Profitability"),
        ("low_risk", "Low Risk"),
        (None, "N/A"),
        ("", "N/A"),
        ("   ", "N/A"),
        (123, "N/A"),
    ],
)
def test_flag_label(code, expected):
    assert df.flag_label(code) == expected


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

def test_fundamentals_config_defaults():
    cfg = FundamentalsConfig()
    assert cfg.enabled is True
    assert cfg.base_url == "http://127.0.0.1:8000"
    assert cfg.timeout_seconds == 3.0
    assert PipelineConfig().fundamentals.enabled is True


def test_fundamentals_config_from_real_yaml():
    cfg = PipelineConfig.from_yaml(str(REPO_ROOT / "src" / "config.yaml"))
    assert cfg.fundamentals.enabled is True
    assert cfg.fundamentals.base_url == "http://127.0.0.1:8000"
    assert cfg.fundamentals.timeout_seconds > 0


def test_fundamentals_config_missing_file_defaults(tmp_path):
    cfg = PipelineConfig.from_yaml(str(tmp_path / "nonexistent.yaml"))
    assert cfg.fundamentals.enabled is True
    assert cfg.fundamentals.base_url == "http://127.0.0.1:8000"
    assert cfg.fundamentals.timeout_seconds == 3.0


def test_fundamentals_config_base_url_stripped():
    cfg = FundamentalsConfig(base_url="  http://127.0.0.1:8000/  ")
    assert cfg.base_url == "http://127.0.0.1:8000"


def test_fundamentals_config_custom_yaml(tmp_path):
    path = tmp_path / "cfg.yaml"
    path.write_text(
        "fundamentals:\n"
        "  enabled: false\n"
        "  base_url: http://example.test:9000/\n"
        "  timeout_seconds: 5.5\n",
        encoding="utf-8",
    )
    cfg = PipelineConfig.from_yaml(str(path))
    assert cfg.fundamentals.enabled is False
    assert cfg.fundamentals.base_url == "http://example.test:9000"
    assert cfg.fundamentals.timeout_seconds == 5.5


@pytest.mark.parametrize("bad", [0, -1, -0.5, True, False, math.inf, math.nan, "abc"])
def test_fundamentals_config_invalid_timeout_rejected(bad):
    with pytest.raises(ValidationError):
        FundamentalsConfig(timeout_seconds=bad)


def test_fundamentals_config_timeout_none_falls_back():
    assert FundamentalsConfig(timeout_seconds=None).timeout_seconds == 3.0


def test_fundamentals_config_invalid_enabled_rejected():
    with pytest.raises(ValidationError):
        FundamentalsConfig(enabled="yes")


def test_fundamentals_config_empty_base_url_rejected():
    with pytest.raises(ValidationError):
        FundamentalsConfig(base_url="   ")
