"""Page-level layout helpers: CSS loading, headers, section titles, cards, navigation."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any

import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

# Registry of st.Page objects, filled by app.py on every run so that views can
# navigate with st.switch_page() without importing app.py (avoids cycles).
PAGES: dict[str, Any] = {}


def load_css() -> None:
    """Inject the custom stylesheet."""
    css = (ASSETS_DIR / "style.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def go_to(page_key: str) -> None:
    """Navigate to a registered page."""
    page = PAGES.get(page_key)
    if page is not None:
        st.switch_page(page)


def page_header(eyebrow: str, title: str, description: str = "") -> None:
    st.markdown(
        f"""<div class="page-header"><span class="eyebrow">{html.escape(eyebrow)}</span>
        <h1>{html.escape(title)}</h1><p>{description}</p></div>""",
        unsafe_allow_html=True,
    )


def section_title(title: str) -> None:
    st.markdown(
        f'<div class="section-title"><div class="bar"></div><h3>{html.escape(title)}</h3></div>',
        unsafe_allow_html=True,
    )


def card(title: str, body_html: str, icon: str = "", tone: str = "navy", extra: str = "") -> str:
    """Return the HTML of a rounded card (render with st.markdown(..., unsafe_allow_html=True))."""
    icon_html = f'<div class="icon {tone_class(tone)}">{icon}</div>' if icon else ""
    return (f'<div class="card accent-{tone}">{icon_html}<h4>{html.escape(title)}</h4>'
            f'{body_html}{extra}</div>')


def tone_class(tone: str) -> str:
    return {"navy": "navy", "teal": "teal", "purple": "purple"}.get(tone, "navy")


def callout(text_html: str, tone: str = "info") -> None:
    st.markdown(f'<div class="callout {tone}">{text_html}</div>', unsafe_allow_html=True)


def html_table(headers: list[str], rows: list[list[Any]]) -> str:
    """Small static HTML table with the 'clean' style (cells are inserted as given)."""
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<table class="clean"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def footer() -> None:
    st.markdown(
        '<div class="footer-note">SieveLab – High-Performance Arithmetic Computing · '
        "All performance figures shown in this application are measured live on this machine.</div>",
        unsafe_allow_html=True,
    )
