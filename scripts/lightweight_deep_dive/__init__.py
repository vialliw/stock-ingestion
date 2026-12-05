"""Project-owned static Streamlit component for the Deep Dive tab (LC-T2).

A plain HTML/JS frontend bundle served by
``streamlit.components.v1.declare_component`` from ``frontend/`` —
no React, no Node build, and no CDN or runtime internet dependency.
TradingView Lightweight Charts is vendored at
``frontend/vendor/lightweight-charts.standalone.production.js``.

Public API::

    render_deep_dive_chart(payload, height=720, key=None)

``payload`` is the dict produced by ``src.deep_dive.build_chart_payload``
(``meta`` / ``options`` / ``series`` / ``toggles``).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Optional

# Exact vendored library version (LC-T2 contract item 1).  The frontend
# bundle and its license live under frontend/vendor/.
LIGHTWEIGHT_CHARTS_VERSION = "5.0.8"

COMPONENT_NAME = "lightweight_deep_dive"
FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"

# Lazily created by ``_declared_component`` so that importing this module
# in tests has no Streamlit side effects.
_component = None


def _declared_component():
    """Return the declared component callable, creating it on first use."""
    global _component
    if _component is None:
        import streamlit.components.v1 as components

        _component = components.declare_component(
            COMPONENT_NAME, path=str(FRONTEND_DIR)
        )
    return _component


def _validate_payload(payload: Any) -> Mapping[str, Any]:
    """Validate ``payload`` is a strict-JSON-serializable mapping.

    Returns ``payload`` unchanged on success.  Raises ``ValueError`` for
    non-mapping input or any value that cannot be serialized with
    ``allow_nan=False`` (NaN/Infinity must never reach the frontend).
    """
    if not isinstance(payload, Mapping):
        raise ValueError(
            "payload must be a build_chart_payload mapping; got %r"
            % (type(payload).__name__,)
        )
    try:
        json.dumps(payload, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "payload is not strict-JSON serializable: %s" % exc
        ) from exc
    return payload


def render_deep_dive_chart(
    payload: Mapping[str, Any],
    height: int = 720,
    key: Optional[str] = None,
) -> Any:
    """Render the Deep Dive chart inside Streamlit.

    Parameters
    ----------
    payload:
        Dict produced by ``src.deep_dive.build_chart_payload`` with
        ``series`` keys ``candles``, ``volume``, ``wma_fast``,
        ``wma_slow``, ``ppo``, ``ppo_signal``, ``ppo_histogram``,
        ``bollinger_upper``, ``bollinger_central``, ``bollinger_lower``,
        ``atr`` and a ``toggles`` map over the six contract toggle keys.
    height:
        Iframe height in pixels (desktop-appropriate default 720).
    key:
        Optional Streamlit widget key.

    Returns the component value (``None`` — the component is display-only
    and never posts a value back).
    """
    validated = _validate_payload(payload)
    component = _declared_component()
    return component(
        payload=validated,
        height=int(height),
        key=key,
        default=None,
    )
