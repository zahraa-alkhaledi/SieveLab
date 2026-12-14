"""Paginated, filterable results table that never sends more than one page to the browser."""

from __future__ import annotations

import math

import numpy as np
import streamlit as st

from algorithms import ArithmeticResult
from utils.export import frame_from_columns, result_columns, result_to_csv_bytes

PAGE_SIZES = [25, 50, 100, 250, 500]


def render_results_table(result: ArithmeticResult, key: str = "results") -> None:
    """Interactive explorer for an ArithmeticResult (search, filter, sort, paginate, export)."""
    columns = result_columns(result)
    value_columns = [c for c in ("φ(n)", "τ(n)", "σ(n)") if c in columns]

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([1.3, 1.1, 1.1, 1.0])
        status_filter = c1.selectbox(
            "Filter", ["All numbers", "Prime numbers only", "Composite numbers only"], key=f"{key}_filter")
        range_from = c2.number_input("From n", 1, result.n_max, 1, key=f"{key}_from")
        range_to = c3.number_input("To n", 1, result.n_max, result.n_max, key=f"{key}_to")
        search = c4.text_input("Search number", placeholder="e.g. 360", key=f"{key}_search")

        s1, s2, s3 = st.columns([1.3, 1.1, 2.1])
        sort_column = s1.selectbox("Sort by", ["Number"] + value_columns, key=f"{key}_sort")
        descending = s2.toggle("Descending", value=False, key=f"{key}_desc")
        page_size = s3.select_slider("Rows per page", PAGE_SIZES, value=50, key=f"{key}_page_size")

    # ---- build the row selection with vectorised NumPy masks ---------------
    lo, hi = int(min(range_from, range_to)), int(max(range_from, range_to))
    mask = np.zeros(result.n_max, dtype=bool)
    mask[lo - 1:hi] = True
    status = columns["status_code"]
    if status_filter == "Prime numbers only":
        mask &= status == 1
    elif status_filter == "Composite numbers only":
        mask &= status == 0

    search = (search or "").strip().replace(",", "")
    if search:
        if search.isdigit() and 1 <= int(search) <= result.n_max:
            target = int(search)
            row = frame_from_columns(columns, np.array([target - 1]))
            st.success(f"Search result for n = {target:,}")
            st.dataframe(row, hide_index=True, width="stretch")
        else:
            st.warning(f"Please enter a whole number between 1 and {result.n_max:,} to search.")

    indices = np.flatnonzero(mask)
    if sort_column != "Number":
        order = np.argsort(columns[sort_column][indices], kind="stable")
        indices = indices[order]
    if descending:
        indices = indices[::-1]

    total_rows = int(indices.size)
    pages = max(1, math.ceil(total_rows / page_size))
    p1, p2 = st.columns([1, 3])
    page = p1.number_input(f"Page (1–{pages:,})", 1, pages, 1, key=f"{key}_page_{status_filter}_{sort_column}_{descending}_{page_size}_{lo}_{hi}")
    start = (int(page) - 1) * page_size
    page_indices = indices[start:start + page_size]
    p2.markdown(
        f"<div style='padding-top:2rem;color:#64748B'>Showing rows {start + 1 if total_rows else 0:,}–"
        f"{start + page_indices.size:,} of <b>{total_rows:,}</b> matching numbers</div>",
        unsafe_allow_html=True)

    frame = frame_from_columns(columns, page_indices)
    st.dataframe(
        frame, hide_index=True, width="stretch", height=min(38 + 35 * len(frame), 560),
        column_config={"Number": st.column_config.NumberColumn(format="%d")},
    )

    d1, d2 = st.columns(2)
    d1.download_button(
        "Download filtered rows (CSV)", data=result_to_csv_bytes(result, indices) if total_rows <= 50_000 else b"",
        file_name=f"sievelab_filtered_N{result.n_max}.csv", mime="text/csv",
        disabled=total_rows > 50_000, width="stretch",
        help="Available when at most 50,000 rows match; use the full export otherwise.",
        key=f"{key}_dl_filtered")
    if d2.button("Prepare full CSV export", width="stretch", key=f"{key}_prep_full"):
        with st.spinner("Serialising all rows to CSV…"):
            st.session_state[f"{key}_full_csv"] = (result.n_max, result.algorithm, result_to_csv_bytes(result))
    prepared = st.session_state.get(f"{key}_full_csv")
    if prepared and prepared[0] == result.n_max and prepared[1] == result.algorithm:
        d2.download_button(
            f"Download all {result.n_max:,} rows (CSV, {len(prepared[2]) / 1e6:.1f} MB)", data=prepared[2],
            file_name=f"sievelab_results_N{result.n_max}.csv", mime="text/csv", type="primary",
            width="stretch", key=f"{key}_dl_full")
