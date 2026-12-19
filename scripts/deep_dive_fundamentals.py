"""Best-effort client for the Ticker Fundamentals API (LC-T8).

Pure and importable without any UI framework: callers inject a session
(or transport) and this module maps every HTTP/transport outcome onto a
``FetchResult`` status instead of raising.  Contract:
``B:/projects/fundamental_stock_ranking/docs/ticker_api.md``.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Optional

import requests

__all__ = [
    "DEFAULT_BASE_URL",
    "TICKER_RE",
    "OK",
    "NOT_FOUND",
    "UNAVAILABLE",
    "UNREACHABLE",
    "UNSUPPORTED",
    "BAD_DATA",
    "FetchResult",
    "fetch_fundamentals",
    "fetch_fundamental_dates",
    "format_percentile",
    "format_money",
    "format_rank",
    "flag_label",
]

DEFAULT_BASE_URL = "http://127.0.0.1:8000"

TICKER_RE = re.compile(r"^[A-Za-z0-9.\-]{1,12}$")

OK = "OK"
NOT_FOUND = "NOT_FOUND"
UNAVAILABLE = "UNAVAILABLE"
UNREACHABLE = "UNREACHABLE"
UNSUPPORTED = "UNSUPPORTED"
BAD_DATA = "BAD_DATA"


@dataclass
class FetchResult:
    status: str
    profile: Optional[dict] = None
    analysis_date: Optional[str] = None
    detail: str = ""


def _normalize_ticker(ticker) -> Optional[str]:
    if not isinstance(ticker, str):
        return None
    normalized = ticker.strip().upper()
    return normalized if TICKER_RE.fullmatch(normalized) else None


def _base_url(base_url) -> str:
    if not isinstance(base_url, str) or not base_url.strip():
        return DEFAULT_BASE_URL
    return base_url.strip().rstrip("/")


def _header(headers, name: str):
    if not headers:
        return None
    try:
        return headers.get(name) or headers.get(name.lower())
    except AttributeError:
        return None


def _getter(session):
    if session is None:
        return requests.get
    return getattr(session, "get", session)


def _http_error(status_code, headers) -> FetchResult:
    if status_code == 404:
        return FetchResult(NOT_FOUND, detail="HTTP 404")
    if status_code == 422:
        return FetchResult(UNSUPPORTED, detail="HTTP 422")
    if status_code == 503:
        retry_after = _header(headers, "Retry-After")
        detail = (
            f"HTTP 503 (Retry-After: {retry_after})" if retry_after else "HTTP 503"
        )
        return FetchResult(UNAVAILABLE, detail=detail)
    return FetchResult(BAD_DATA, detail=f"HTTP {status_code}")


def _request(getter, url, params, timeout):
    """Return (response, None) or (None, error FetchResult)."""
    kwargs = {"timeout": timeout}
    if params is not None:
        kwargs["params"] = params
    try:
        return getter(url, **kwargs), None
    except requests.RequestException as exc:
        detail = str(exc) or type(exc).__name__
        return None, FetchResult(UNREACHABLE, detail=detail)


def _parse_json(response):
    """Return (body, None) or (None, BAD_DATA FetchResult)."""
    try:
        return response.json(), None
    except Exception as exc:
        return None, FetchResult(BAD_DATA, detail=f"malformed JSON response: {exc}")


def fetch_fundamentals(ticker, base_url=DEFAULT_BASE_URL, date=None, timeout=3.0, session=None) -> FetchResult:
    normalized = _normalize_ticker(ticker)
    if normalized is None:
        return FetchResult(UNSUPPORTED, detail=f"unsupported ticker: {ticker!r}")
    url = f"{_base_url(base_url)}/api/v1/fundamentals/{normalized}"
    params = {"date": date} if date else None
    response, error = _request(_getter(session), url, params, timeout)
    if error is not None:
        return error
    headers = getattr(response, "headers", None) or {}
    status_code = getattr(response, "status_code", None)
    if status_code != 200:
        return _http_error(status_code, headers)
    body, error = _parse_json(response)
    if error is not None:
        return error
    if not isinstance(body, dict):
        return FetchResult(
            BAD_DATA, detail=f"expected JSON object, got {type(body).__name__}"
        )
    if not body.get("ticker"):
        return FetchResult(BAD_DATA, detail="missing 'ticker' in response")
    analysis_date = body.get("analysis_date") or _header(headers, "X-Analysis-Date")
    return FetchResult(OK, profile=body, analysis_date=analysis_date)


def fetch_fundamental_dates(ticker, base_url=DEFAULT_BASE_URL, timeout=3.0, session=None) -> FetchResult:
    normalized = _normalize_ticker(ticker)
    if normalized is None:
        return FetchResult(UNSUPPORTED, detail=f"unsupported ticker: {ticker!r}")
    url = f"{_base_url(base_url)}/api/v1/fundamentals/{normalized}/dates"
    response, error = _request(_getter(session), url, None, timeout)
    if error is not None:
        return error
    headers = getattr(response, "headers", None) or {}
    status_code = getattr(response, "status_code", None)
    if status_code != 200:
        return _http_error(status_code, headers)
    body, error = _parse_json(response)
    if error is not None:
        return error
    if not isinstance(body, dict):
        return FetchResult(
            BAD_DATA, detail=f"expected JSON object, got {type(body).__name__}"
        )
    dates = body.get("dates")
    if not isinstance(dates, list):
        return FetchResult(BAD_DATA, detail="missing 'dates' list in response")
    return FetchResult(OK, profile={"dates": list(dates)})


def _finite_float(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def format_percentile(value) -> str:
    number = _finite_float(value)
    return "N/A" if number is None else f"{number:.1f}"


def format_money(value) -> str:
    number = _finite_float(value)
    if number is None:
        return "N/A"
    sign = "-" if number < 0 else ""
    magnitude = abs(number)
    if magnitude >= 1e9:
        return f"{sign}${magnitude / 1e9:.1f}B"
    if magnitude >= 1e6:
        return f"{sign}${magnitude / 1e6:.1f}M"
    if magnitude >= 1e3:
        return f"{sign}${magnitude / 1e3:.0f}K"
    return f"{sign}${magnitude:.0f}"


def format_rank(rank, total) -> str:
    rank_value = _finite_float(rank)
    total_value = _finite_float(total)
    if rank_value is None or total_value is None:
        return "N/A"
    if rank_value <= 0 or total_value <= 0:
        return "N/A"
    if not rank_value.is_integer() or not total_value.is_integer():
        return "N/A"
    return f"#{int(rank_value)} of {int(total_value)}"


def flag_label(code) -> str:
    if not isinstance(code, str):
        return "N/A"
    cleaned = " ".join(code.replace("_", " ").replace("-", " ").split())
    return cleaned.title() if cleaned else "N/A"
