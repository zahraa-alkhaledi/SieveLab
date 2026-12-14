"""Metric cards and number formatting."""

from __future__ import annotations

import html
import math

import streamlit as st


def format_seconds(seconds: float | None) -> str:
    """Format a duration with an adaptive unit (µs, ms, s)."""
    if seconds is None or (isinstance(seconds, float) and math.isnan(seconds)):
        return "—"
    if seconds < 1e-3:
        return f"{seconds * 1e6:,.1f} µs"
    if seconds < 1:
        return f"{seconds * 1e3:,.2f} ms"
    return f"{seconds:,.3f} s"


def format_number(value: float | int | None, digits: int = 2) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    if isinstance(value, int) or float(value).is_integer():
        return f"{int(value):,}"
    return f"{value:,.{digits}f}"


def metric_card(label: str, value: str, sub: str = "", tone: str = "navy", state: str = "") -> str:
    """HTML for one metric card. ``state`` may be 'ok' or 'bad' to colour the value."""
    # Greek letters must keep their case (uppercase φ would read as Φ, a different symbol)
    keep_case = ' style="text-transform:none;letter-spacing:.02em"' if any(ch in label for ch in "φτσπ") else ""
    return (
        f'<div class="metric-card {tone} {state}"><div class="label"{keep_case}>{html.escape(label)}</div>'
        f'<div class="value">{html.escape(value)}</div>'
        f'<div class="sub">{html.escape(sub)}</div></div>'
    )


def metric_row(cards: list[tuple], columns: int | None = None) -> None:
    """Render a row of metric cards. Each item: (label, value[, sub[, tone[, state]]])."""
    cols = st.columns(columns or len(cards))
    tones = ["navy", "teal", "purple"]
    for index, (col, item) in enumerate(zip(cols, cards)):
        label, value, *rest = item
        sub = rest[0] if len(rest) > 0 else ""
        tone = rest[1] if len(rest) > 1 else tones[index % 3]
        state = rest[2] if len(rest) > 2 else ""
        with col:
            st.markdown(metric_card(label, value, sub, tone, state), unsafe_allow_html=True)
