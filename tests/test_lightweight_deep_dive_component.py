"""Static/contract tests for the Lightweight Charts Deep Dive component (LC-T2).

No Node is installed, so these tests validate the component statically:
file presence/size, no-CDN invariant, vendored version/license metadata,
the Python wrapper API and strict-JSON serialization behavior, and the
key behavioral contracts in the JS source (candlestick series, pane
indices, visible logical-range subscription, requestAnimationFrame
throttling, typical-price binning, left-edge anchoring, autoscale
disabled, all six toggle keys).
"""

from __future__ import annotations

import inspect
import json
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
COMPONENT_DIR = REPO_ROOT / "scripts" / "lightweight_deep_dive"
FRONTEND_DIR = COMPONENT_DIR / "frontend"
VENDOR_DIR = FRONTEND_DIR / "vendor"

INIT_PY = COMPONENT_DIR / "__init__.py"
INDEX_HTML = FRONTEND_DIR / "index.html"
CHART_JS = FRONTEND_DIR / "deep_dive_chart.js"
VENDOR_JS = VENDOR_DIR / "lightweight-charts.standalone.production.js"
LICENSE_TXT = VENDOR_DIR / "LIGHTWEIGHT_CHARTS_LICENSE.txt"

EXPECTED_VERSION = "5.0.8"

TOGGLE_KEYS = (
    "wma_fast",
    "wma_slow",
    "ppo",
    "bollinger",
    "atr",
    "volume_profile",
)

SERIES_KEYS = (
    "candles",
    "volume",
    "wma_fast",
    "wma_slow",
    "ppo",
    "ppo_signal",
    "ppo_histogram",
    "bollinger_upper",
    "bollinger_central",
    "bollinger_lower",
    "atr",
)


@pytest.fixture(scope="module")
def js_source() -> str:
    return CHART_JS.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def html_source() -> str:
    return INDEX_HTML.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def init_source() -> str:
    return INIT_PY.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def wrapper_module():
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    try:
        import lightweight_deep_dive as module
    finally:
        sys.path.remove(str(REPO_ROOT / "scripts"))
    return module


# ---------------------------------------------------------------------------
# File presence and non-triviality.
# ---------------------------------------------------------------------------


class TestFilesExist:
    @pytest.mark.parametrize(
        "path",
        [INIT_PY, INDEX_HTML, CHART_JS, VENDOR_JS, LICENSE_TXT],
        ids=lambda p: p.name,
    )
    def test_output_files_exist_and_nontrivial(self, path: Path):
        assert path.is_file(), f"missing {path}"
        assert path.stat().st_size > 500, f"{path} is suspiciously small"

    def test_vendor_js_is_full_standalone_bundle(self):
        assert VENDOR_JS.stat().st_size > 100_000

    def test_license_is_full_text(self):
        assert LICENSE_TXT.stat().st_size > 1_000


# ---------------------------------------------------------------------------
# No-CDN / no-network invariant.
# ---------------------------------------------------------------------------


class TestNoCdnInvariant:
    def test_no_http_or_https_in_component_files(self, js_source, html_source):
        combined = js_source + html_source
        assert "http://" not in combined
        assert "https://" not in combined

    def test_no_script_src_to_external_host(self, html_source):
        for src in re.findall(r'<script[^>]*src="([^"]+)"', html_source):
            assert not src.startswith(("//", "http")), src
            assert (FRONTEND_DIR / src).is_file(), f"missing vendored {src}"

    def test_no_fetch_xhr_or_import_in_js(self, js_source):
        for token in ("fetch(", "XMLHttpRequest", "import(", "axios", "cdn."):
            assert token not in js_source, token


# ---------------------------------------------------------------------------
# Version and license metadata.
# ---------------------------------------------------------------------------


class TestVersionAndLicense:
    def test_vendor_bundle_is_exactly_5_0_8(self):
        head = VENDOR_JS.read_text(encoding="utf-8", errors="replace")[:2048]
        assert "v5.0.8" in head
        tail = VENDOR_JS.read_text(encoding="utf-8", errors="replace")[-2048:]
        assert '"5.0.8"' in tail

    def test_license_is_apache_2(self):
        text = LICENSE_TXT.read_text(encoding="utf-8")
        assert "Apache License" in text
        assert "Version 2.0" in text

    def test_version_constant_matches(self, js_source, init_source):
        assert f"LIGHTWEIGHT_CHARTS_VERSION = '{EXPECTED_VERSION}'" in js_source
        assert f'LIGHTWEIGHT_CHARTS_VERSION = "{EXPECTED_VERSION}"' in init_source


# ---------------------------------------------------------------------------
# Python wrapper API.
# ---------------------------------------------------------------------------


class TestPythonWrapper:
    def test_render_deep_dive_chart_callable(self, wrapper_module):
        assert callable(wrapper_module.render_deep_dive_chart)

    def test_signature_defaults(self, wrapper_module):
        sig = inspect.signature(wrapper_module.render_deep_dive_chart)
        params = list(sig.parameters.values())
        assert params[0].name == "payload"
        assert params[1].name == "height" and params[1].default == 720
        assert params[2].name == "key" and params[2].default is None

    def test_declare_component_with_static_path(self, init_source):
        assert "declare_component" in init_source
        assert "path=" in init_source
        assert "frontend" in init_source

    def test_module_import_has_no_streamlit_side_effects(self, wrapper_module):
        # Lazy declaration: streamlit.components.v1 must NOT be imported
        # at module import time.
        assert wrapper_module._component is None

    def test_validate_payload_rejects_non_mapping(self, wrapper_module):
        for bad in (None, [], "x", 42, 1.5):
            with pytest.raises(ValueError):
                wrapper_module._validate_payload(bad)

    def test_validate_payload_rejects_nan(self, wrapper_module):
        with pytest.raises(ValueError):
            wrapper_module._validate_payload(
                {"meta": {}, "series": {"candles": [{"v": float("nan")}]}}
            )

    def test_validate_payload_rejects_inf(self, wrapper_module):
        with pytest.raises(ValueError):
            wrapper_module._validate_payload(
                {"meta": {}, "series": {"candles": [{"v": float("inf")}]}}
            )

    def test_validate_payload_accepts_real_payload(self, wrapper_module):
        pytest.importorskip("src.deep_dive")
        import pandas as pd
        import src.deep_dive as dd

        df = pd.DataFrame(
            {
                "Date": pd.to_datetime(["2026-01-05", "2026-01-06"]),
                "Ticker": ["AAA", "AAA"],
                "Open": [10.0, 11.0],
                "High": [12.0, 12.5],
                "Low": [9.0, 10.5],
                "Close": [11.0, 12.0],
                "Volume": [100.0, 110.0],
            }
        )
        payload = dd.build_chart_payload(
            df, "AAA", "daily", {k: True for k in TOGGLE_KEYS}
        )
        assert wrapper_module._validate_payload(payload) is payload
        # Round-trips through strict JSON (allow_nan=False).
        json.dumps(payload, allow_nan=False)


# ---------------------------------------------------------------------------
# Static JS contract checks.
# ---------------------------------------------------------------------------


class TestJsContract:
    def test_candlestick_series_only_no_ohlc_bars(self, js_source):
        assert "CandlestickSeries" in js_source
        assert "BarSeries" not in js_source

    def test_volume_histogram_in_lower_pane(self, js_source):
        assert re.search(
            r"addSeries\(\s*LightweightCharts\.HistogramSeries,\s*"
            r"\{\s*priceFormat:\s*\{\s*type:\s*'volume'\s*\}[^}]*\},\s*1",
            js_source,
        ), "volume histogram must be created in pane index 1"

    def test_ppo_and_atr_dynamic_panes(self, js_source):
        assert re.search(r"toggles\.ppo", js_source)
        assert re.search(r"toggles\.atr", js_source)
        # Both gate a dynamically-numbered pane.
        assert re.search(r"ppoPane\s*=\s*nextPane", js_source)
        assert re.search(r"atrPane\s*=\s*nextPane", js_source)

    def test_all_toggle_keys_present(self, js_source):
        for key in TOGGLE_KEYS:
            assert f"'{key}'" in js_source, key

    def test_all_series_keys_present(self, js_source):
        for key in SERIES_KEYS:
            assert key in js_source, key

    def test_visible_logical_range_subscription(self, js_source):
        assert "subscribeVisibleLogicalRangeChange" in js_source
        assert "getVisibleLogicalRange" in js_source

    def test_request_animation_frame_throttling(self, js_source):
        assert "requestAnimationFrame" in js_source
        # At-most-one-recalc-per-frame guard flag.
        assert "rafPending" in js_source

    def test_typical_price_expression(self, js_source):
        assert re.search(
            r"\(bar\.high\s*\+\s*bar\.low\s*\+\s*bar\.close\)\s*/\s*3",
            js_source,
        ), "typical price must be exactly (high + low + close) / 3"

    def test_automatic_bin_count_rule(self, js_source):
        # clamp(24, 80, floor(paneHeightPx / 8))
        assert re.search(r"Math\.floor\([^\n]*/\s*PROFILE_PX_PER_BIN\)", js_source)
        assert re.search(r"Math\.max\(\s*PROFILE_MIN_BINS", js_source)
        assert re.search(r"Math\.min\(\s*PROFILE_MAX_BINS", js_source)
        assert "PROFILE_MIN_BINS = 24" in js_source
        assert "PROFILE_MAX_BINS = 80" in js_source
        assert "PROFILE_PX_PER_BIN = 8" in js_source

    def test_left_edge_anchor_and_normalization(self, js_source):
        assert "PROFILE_ANCHOR_X = 0" in js_source
        assert re.search(r"fillRect\(PROFILE_ANCHOR_X", js_source)
        assert "bin.volume / profile.maxVolume" in js_source

    def test_no_autoscale_impact(self, js_source):
        assert "autoscaleInfo" in js_source
        assert re.search(
            r"autoscaleInfo\s*=\s*function\s*\(\s*\)\s*\{\s*return\s+null",
            js_source,
        ), "autoscaleInfo must return null so the profile never affects price autoscaling"

    def test_primitive_attach_and_coordinate_space(self, js_source):
        assert "attachPrimitive" in js_source
        assert "priceToCoordinate" in js_source
        assert re.search(
            r"useMediaCoordinateSpace|useBitmapCoordinateSpace", js_source
        )

    def test_crosshair_readout(self, js_source):
        assert "subscribeCrosshairMove" in js_source
        for label in ("O ", "H ", "L ", "C ", "Vol"):
            assert label in js_source

    def test_defensive_empty_data_and_dispose(self, js_source):
        assert "empty-state" in js_source
        assert re.search(r"chart\.remove\(\)", js_source)
        assert "ResizeObserver" in js_source

    def test_lightweight_charts_global_and_no_react(self, js_source, html_source):
        assert "LightweightCharts" in js_source
        assert "react" not in html_source.lower()
        assert "react" not in js_source.lower()


# ---------------------------------------------------------------------------
# Streamlit host<->iframe protocol compliance (LC-T2R).
#
# Live deployment smoke proved the component iframe stayed display:none at a
# 0x0 rect because every host-bound message was posted WITHOUT the required
# isStreamlitMessage:true flag — the Streamlit component host silently drops
# unflagged messages, so componentReady never registered.  Posting a
# compliant {isStreamlitMessage:true, type:'streamlit:componentReady',
# apiVersion:1} from the same iframe made it visible and rendered the chart.
#
# These tests RESOLVE the actual envelope each postToHost({...}) call site
# produces — a small Python mirror of the JS merge semantics — rather than
# merely grepping for token names.  They fail on the defective
# implementation (raw `postMessage(message, '*')`) therefore.
# ---------------------------------------------------------------------------


def _balanced_region(source: str, open_index: int, open_ch: str, close_ch: str) -> str:
    """Return text between the balanced delimiter pair starting at
    ``open_index`` (exclusive of the delimiters)."""
    assert source[open_index] == open_ch
    depth = 0
    for i in range(open_index, len(source)):
        ch = source[i]
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return source[open_index + 1 : i]
    raise AssertionError(f"unbalanced {open_ch}{close_ch} at index {open_index}")


def _split_top_level(text: str) -> list:
    """Split ``text`` on commas not nested inside (), [] or {}."""
    parts, depth, current = [], 0, []
    for ch in text:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    tail = "".join(current)
    if tail.strip():
        parts.append(tail)
    return parts


def _js_scalar(text: str):
    """Parse a flat JS scalar; opaque expressions (Math.ceil(px)) pass
    through as raw strings — only flag/type/apiVersion keys are asserted."""
    t = text.strip()
    if t == "true":
        return True
    if t == "false":
        return False
    if len(t) >= 2 and t[0] == t[-1] and t[0] in "'\"":
        return t[1:-1]
    if re.fullmatch(r"-?\d+", t):
        return int(t)
    return t


def _parse_js_object_literal(expr: str) -> dict:
    """Parse a flat ``{ key: scalar, ... }`` JS object literal to a dict."""
    expr = expr.strip()
    assert expr.startswith("{") and expr.endswith("}"), expr
    result = {}
    for pair in _split_top_level(expr[1:-1]):
        key, sep, value = pair.partition(":")
        assert sep, f"not a key:value pair: {pair!r}"
        result[key.strip().strip("'\"")] = _js_scalar(value)
    return result


def _extract_function_body(source: str, name: str) -> str:
    """Return the body text of ``function name(...) { ... }``."""
    m = re.search(r"function\s+" + re.escape(name) + r"\s*\(", source)
    assert m, f"function {name}() not found in JS source"
    brace = source.index("{", m.end())
    return _balanced_region(source, brace, "{", "}")


def _post_to_host_body(js_source: str) -> str:
    return _extract_function_body(js_source, "postToHost")


def _posted_expression(js_source: str) -> str:
    """First argument of window.parent.postMessage inside postToHost —
    i.e. the exact expression that becomes event.data on the host."""
    body = _post_to_host_body(js_source)
    m = re.search(r"window\.parent\.postMessage\(", body)
    assert m, "postToHost must post via window.parent.postMessage"
    inner = _balanced_region(body, m.end() - 1, "(", ")")
    return _split_top_level(inner)[0].strip()


def _post_to_host_call_literals(js_source: str) -> list:
    """Object-literal argument of every postToHost({...}) call site."""
    literals = []
    for m in re.finditer(r"postToHost\(\s*", js_source):
        open_idx = m.end()
        if open_idx < len(js_source) and js_source[open_idx] == "{":
            inner = _balanced_region(js_source, open_idx, "{", "}")
            literals.append("{" + inner + "}")
    return literals


def _resolve_envelope(posted_expr: str, message_literal: str) -> dict:
    """Mirror postToHost: resolve which keys actually land in the envelope
    posted to the host for one call-site message literal."""
    if posted_expr == "message":
        # Defective path: raw message posted, no flag stamped.
        return _parse_js_object_literal(message_literal)
    m = re.match(r"Object\.assign\((.*)\)\s*$", posted_expr, re.S)
    assert m, f"unrecognized posted expression: {posted_expr!r}"
    merged = {}
    for src in _split_top_level(m.group(1)):
        src = src.strip()
        if src == "message":
            merged.update(_parse_js_object_literal(message_literal))
        elif src.startswith("{"):
            merged.update(_parse_js_object_literal(src))
        else:
            raise AssertionError(f"unhandled assign source {src!r}")
    return merged


def _resolved_host_messages(js_source: str) -> list:
    """Every postToHost({...}) call site resolved to the actual envelope
    that reaches window.parent.postMessage."""
    posted = _posted_expression(js_source)
    return [
        _resolve_envelope(posted, lit)
        for lit in _post_to_host_call_literals(js_source)
    ]


class TestStreamlitHostProtocol:
    """LC-T2R regression: every iframe->host message must carry
    isStreamlitMessage:true or the Streamlit host drops it and the iframe
    stays display:none (live-smoke proven defect)."""

    def test_every_host_message_carries_is_streamlit_flag(self, js_source):
        resolved = _resolved_host_messages(js_source)
        assert resolved, "no postToHost({...}) call sites found"
        for env in resolved:
            assert env.get("isStreamlitMessage") is True, (
                "host-bound message missing isStreamlitMessage:true — the "
                "Streamlit host drops it and the iframe stays display:none "
                f"at 0x0: {env}"
            )

    def test_component_ready_envelope_exact(self, js_source):
        resolved = _resolved_host_messages(js_source)
        ready = [
            e for e in resolved if e.get("type") == "streamlit:componentReady"
        ]
        assert ready, "no componentReady postToHost call site"
        assert ready[0] == {
            "type": "streamlit:componentReady",
            "apiVersion": 1,
            "isStreamlitMessage": True,
        }

    def test_set_frame_height_envelope(self, js_source):
        resolved = _resolved_host_messages(js_source)
        height_msgs = [
            e for e in resolved if e.get("type") == "streamlit:setFrameHeight"
        ]
        assert height_msgs, "no setFrameHeight postToHost call site"
        for env in height_msgs:
            assert env["isStreamlitMessage"] is True
            assert "height" in env

    def test_flag_stamped_after_caller_fields(self, js_source):
        # The flag must be applied AFTER the caller's fields in the merge so
        # no future call site (e.g. setComponentValue) can unset it.
        posted = _posted_expression(js_source)
        m = re.match(r"Object\.assign\((.*)\)\s*$", posted, re.S)
        assert m, f"posted expression must stamp the flag: {posted!r}"
        sources = [s.strip() for s in _split_top_level(m.group(1))]
        last = _parse_js_object_literal(sources[-1])
        assert last.get("isStreamlitMessage") is True

    def test_single_post_message_sink_no_bypass(self, js_source):
        # All host traffic must funnel through postToHost so nothing can
        # post a raw, unflagged message around the stamp.
        assert js_source.count("window.parent.postMessage") == 1
        assert "window.parent.postMessage" in _post_to_host_body(js_source)

    def test_post_message_target_origin_wildcard(self, js_source):
        body = _post_to_host_body(js_source)
        m = re.search(r"window\.parent\.postMessage\(", body)
        inner = _balanced_region(body, m.end() - 1, "(", ")")
        args = [a.strip() for a in _split_top_level(inner)]
        assert args[-1] == "'*'", f"targetOrigin must be '*': {args[-1]!r}"

    def test_render_listener_contract(self, js_source):
        # Audit of the inbound direction: host->iframe render events are NOT
        # flagged isStreamlitMessage, so the listener must gate on
        # data.type === 'streamlit:render' only — requiring the flag inbound
        # would be the same class of protocol mismatch in reverse.
        body = _extract_function_body(js_source, "onHostMessage")
        assert re.search(r"data\.type\s*!==\s*'streamlit:render'", body)
        assert "args" in body, "render args must be read from event data"
        assert "isStreamlitMessage" not in body, (
            "inbound streamlit:render events are unflagged — gating the "
            "listener on isStreamlitMessage would drop every render"
        )
        assert "addEventListener('message'" in js_source


# ---------------------------------------------------------------------------
# Reference mirror of the JS binning rule (Python-readable fixture).
# The JS is not executable without Node, so the contract constants are
# asserted statically above and the algorithm semantics are pinned here.
# ---------------------------------------------------------------------------


def _python_bin_count(pane_height_px: float) -> int:
    return max(24, min(80, int(pane_height_px) // 8))


def _python_volume_profile(bars, pane_height_px):
    if not bars or not pane_height_px > 0:
        return {"bins": [], "max_volume": 0, "bin_count": 0}
    bin_count = _python_bin_count(pane_height_px)
    tps = [(b["high"] + b["low"] + b["close"]) / 3 for b in bars]
    lo, hi = min(tps), max(tps)
    span = hi - lo
    width = span / bin_count if span > 0 else 1.0
    volumes = [0.0] * bin_count
    for tp, bar in zip(tps, bars):
        idx = int((tp - lo) / width) if span > 0 else 0
        idx = min(max(idx, 0), bin_count - 1)
        volumes[idx] += bar["volume"]
    bins = [
        {
            "price_low": lo + i * width,
            "price_high": lo + (i + 1) * width,
            "volume": volumes[i],
        }
        for i in range(bin_count)
    ]
    return {"bins": bins, "max_volume": max(volumes), "bin_count": bin_count}


class TestVolumeProfileReference:
    @pytest.mark.parametrize(
        "height,expected",
        [(100, 24), (191, 24), (192, 24), (400, 50), (640, 80), (2000, 80)],
    )
    def test_bin_count_clamp(self, height, expected):
        assert _python_bin_count(height) == expected

    def test_typical_price_binning_golden(self):
        bars = [
            {"high": 12.0, "low": 8.0, "close": 11.0, "volume": 10.0},
            {"high": 14.0, "low": 10.0, "close": 13.0, "volume": 30.0},
            {"high": 16.0, "low": 12.0, "close": 15.0, "volume": 20.0},
        ]
        profile = _python_volume_profile(bars, 192)  # -> 24 bins
        assert profile["bin_count"] == 24
        assert profile["max_volume"] == 30.0
        total = sum(b["volume"] for b in profile["bins"])
        assert total == 60.0
        # tp values: 31/3, 37/3, 43/3 -> increasing bins ascending.
        occupied = [b for b in profile["bins"] if b["volume"] > 0]
        assert len(occupied) == 3
        lows = [b["price_low"] for b in occupied]
        assert lows == sorted(lows)

    def test_flat_prices_single_bin(self):
        bars = [
            {"high": 5.0, "low": 5.0, "close": 5.0, "volume": 7.0},
            {"high": 5.0, "low": 5.0, "close": 5.0, "volume": 3.0},
        ]
        profile = _python_volume_profile(bars, 400)
        assert profile["max_volume"] == 10.0
        occupied = [b for b in profile["bins"] if b["volume"] > 0]
        assert len(occupied) == 1

    def test_empty_input(self):
        assert _python_volume_profile([], 400)["bins"] == []
        assert _python_volume_profile([{"high": 1, "low": 1, "close": 1, "volume": 1}], 0)[
            "bins"
        ] == []
