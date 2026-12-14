"""Page 2 — Arithmetic Computation."""

from __future__ import annotations

import streamlit as st

from algorithms import ALGORITHMS, FUNCTION_LABELS, FUNCTION_SYMBOLS, PHI, PRIME, SIGMA, TAU
from benchmarking.memory_analysis import format_bytes, measure_peak_memory
from benchmarking.performance import timed_call
from components.layout import callout, footer, page_header, section_title
from components.metrics import format_seconds, metric_row
from components.tables import render_results_table
from utils.validation import MAX_N_OPTIMIZED, MAX_N_TRADITIONAL, TRADITIONAL_WARNING_N, parse_positive_int

STATE_KEY = "computation_state"
FUNCTION_OPTIONS = [PRIME, PHI, TAU, SIGMA]


def _reset() -> None:
    st.session_state.pop(STATE_KEY, None)
    st.session_state["comp_n_text"] = "10000"
    st.session_state["comp_algorithm"] = "linear"
    st.session_state["comp_functions"] = list(FUNCTION_OPTIONS)
    st.session_state["comp_select_all"] = True
    for key in list(st.session_state):
        if key.startswith("results_"):
            del st.session_state[key]


def _toggle_all() -> None:
    st.session_state["comp_functions"] = list(FUNCTION_OPTIONS) if st.session_state["comp_select_all"] else [PRIME]


def render() -> None:
    page_header("Computation", "Arithmetic Computation",
                "Compute prime status, φ(n), τ(n) and σ(n) for every integer from 1 to N with the algorithm of "
                "your choice. Large result sets are paginated, never sent to the browser in full.")

    st.session_state.setdefault("comp_n_text", "10000")
    st.session_state.setdefault("comp_algorithm", "linear")
    st.session_state.setdefault("comp_functions", list(FUNCTION_OPTIONS))
    st.session_state.setdefault("comp_select_all", True)

    with st.container(border=True):
        c1, c2, c3 = st.columns([1, 1.2, 2])
        c1.text_input("Upper bound N", key="comp_n_text",
                      help=f"1 ≤ N ≤ {MAX_N_OPTIMIZED:,} for sieves; ≤ {MAX_N_TRADITIONAL:,} for the traditional "
                           "algorithm. Accepts 1,000,000 / 1_000_000 / 1e6.")
        c2.selectbox("Algorithm", list(ALGORITHMS), key="comp_algorithm",
                     format_func=lambda k: f"{ALGORITHMS[k].name}  ·  {ALGORITHMS[k].time_complexity}")
        c3.multiselect("Arithmetic functions", FUNCTION_OPTIONS, key="comp_functions",
                       format_func=lambda f: FUNCTION_LABELS[f])
        o1, o2, o3, o4, o5 = st.columns([1.1, 1.2, 1.3, 1, 1])
        o1.checkbox("Select all functions", key="comp_select_all", on_change=_toggle_all)
        measure_memory = o2.checkbox("Measure peak memory", value=True,
                                     help="Runs the algorithm a second time under tracemalloc, "
                                          "separately from the timed run.")
        confirm_slow = o3.checkbox("Allow long baseline runs", value=False,
                                   help=f"Required for the traditional algorithm above N = {TRADITIONAL_WARNING_N:,}.")
        run = o4.button("Compute", type="primary", icon=":material/play_arrow:", width="stretch")
        o5.button("Reset", icon=":material/restart_alt:", width="stretch", on_click=_reset)

    if run:
        algorithm_key = st.session_state["comp_algorithm"]
        spec = ALGORITHMS[algorithm_key]
        limit = MAX_N_TRADITIONAL if algorithm_key == "traditional" else MAX_N_OPTIMIZED
        n_max, error = parse_positive_int(st.session_state["comp_n_text"], 1, limit)
        functions = st.session_state["comp_functions"]
        if error:
            st.error(f"Invalid input size: {error}", icon=":material/error:")
        elif not functions:
            st.error("Select at least one arithmetic function.", icon=":material/error:")
        elif algorithm_key == "traditional" and n_max > TRADITIONAL_WARNING_N and not confirm_slow:
            st.warning(f"The traditional algorithm is O(N√N). For N = {n_max:,} it can take tens of seconds. "
                       "Tick **Allow long baseline runs** to proceed, or choose a sieve algorithm.",
                       icon=":material/hourglass_top:")
        else:
            st.session_state.pop(STATE_KEY, None)
            for key in list(st.session_state):
                if key.startswith("results_"):
                    del st.session_state[key]
            try:
                with st.spinner(f"Running {spec.name} for N = {n_max:,}…"):
                    result, seconds = timed_call(spec.function, n_max, functions)
                peak = None
                if measure_memory:
                    with st.spinner("Measuring peak allocated memory (separate tracemalloc run)…"):
                        peak, _ = measure_peak_memory(spec.function, n_max, functions)
                st.session_state[STATE_KEY] = {
                    "result": result, "seconds": seconds, "peak": peak, "algorithm": spec.name,
                    "functions": list(functions), "status": "Completed", "complexity": spec.time_complexity,
                }
            except MemoryError:
                st.session_state[STATE_KEY] = {"status": "Failed", "algorithm": spec.name}
                st.error("The computation ran out of memory. Try a smaller N.", icon=":material/memory:")

    state = st.session_state.get(STATE_KEY)
    if not state or state.get("status") != "Completed":
        callout("<b>Ready.</b> Enter N, choose an algorithm and the functions, then press <b>Compute</b>. "
                "Try N = 1,000,000 with the Linear Sieve.", "info")
        footer()
        return

    result = state["result"]
    section_title("Summary")
    density = result.prime_count / result.n_max * 100
    metric_row([
        ("Input size", f"{result.n_max:,}", "integers 1..N", "navy"),
        ("Selected algorithm", state["algorithm"], state["complexity"], "purple"),
        ("Total prime numbers", f"{result.prime_count:,}", f"π(N) · density {density:.3f} %", "teal"),
        ("Execution time", format_seconds(state["seconds"]), "single timed run", "navy"),
        ("Peak allocated memory", format_bytes(state["peak"]) if state["peak"] is not None else "not measured",
         "tracemalloc, separate run", "purple"),
        ("Computation status", "Completed", " · ".join(FUNCTION_SYMBOLS[f] for f in state["functions"]),
         "teal", "ok"),
    ], columns=6)
    st.caption("The execution time covers only the algorithm call; building the table and exporting CSV are "
               "excluded. Use the Benchmarking page for repeated, statistically summarised measurements.")

    section_title("Results")
    render_results_table(result, key="results")
    footer()
