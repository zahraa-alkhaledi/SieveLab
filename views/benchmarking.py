"""Page 4 — Performance Benchmarking."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from algorithms import ALGORITHMS, FUNCTION_LABELS, PHI, PRIME, SIGMA, TAU
from benchmarking.comparison import DEFAULT_SIZES, RESULTS_DIR, load_report, run_benchmark, save_report
from components import charts
from components.layout import callout, footer, page_header, section_title
from components.metrics import format_seconds, metric_row
from utils.export import dataframe_to_csv_bytes
from utils.validation import MAX_N_OPTIMIZED, parse_size_list

REPORT_KEY = "benchmark_report"
SOURCE_KEY = "benchmark_report_source"
APP_STEM = "benchmark_app_latest"


def render() -> None:
    page_header("Experiments", "Performance Benchmarking",
                "Repeatable experiments over several input sizes. Every number on this page is measured by "
                "executing the algorithms on this computer — nothing is simulated, cached or estimated.")

    with st.form("benchmark_form", border=True):
        c1, c2 = st.columns([2, 1.3])
        sizes = c1.multiselect("Input sizes", DEFAULT_SIZES + [5_000_000], default=DEFAULT_SIZES,
                               format_func=lambda n: f"{n:,}")
        custom = c2.text_input("Custom sizes (optional)", placeholder="e.g. 50000 250000 2e6",
                               help="Separate values with spaces, commas or semicolons. Do not use thousands separators.")
        d1, d2 = st.columns([1.3, 2])
        algorithms = d1.multiselect("Algorithms", list(ALGORITHMS), default=list(ALGORITHMS),
                                    format_func=lambda k: ALGORITHMS[k].name)
        functions = d2.multiselect("Arithmetic functions (identical for every algorithm)", [PRIME, PHI, TAU, SIGMA],
                                   default=[PRIME, PHI, TAU, SIGMA], format_func=lambda f: FUNCTION_LABELS[f])
        e1, e2, e3, e4, e5 = st.columns(5)
        repetitions = e1.number_input("Repetitions", 1, 50, 5)
        warmup = e2.number_input("Warm-up runs", 0, 10, 1)
        budget = e3.number_input("Time budget per experiment (s)", 5, 3600, 120,
                                 help="If the projected time of an experiment (warm-up + repetitions) exceeds this "
                                      "budget, it is skipped and labelled 'Skipped' instead of blocking the app.")
        measure_memory = e4.checkbox("Measure memory", value=True)
        verify = e5.checkbox("Verify outputs", value=True)
        submitted = st.form_submit_button("Run benchmark", type="primary", icon=":material/speed:")

    l1, l2 = st.columns([1, 3])
    if l1.button("Load saved results", icon=":material/folder_open:",
                 help="Load the most recent results stored in the results/ folder."):
        report = load_report(RESULTS_DIR, APP_STEM) or load_report(RESULTS_DIR, "benchmark")
        if report is None:
            st.warning("No saved benchmark results were found in the results/ folder.")
        else:
            st.session_state[REPORT_KEY] = report
            st.session_state[SOURCE_KEY] = f"Loaded from results/ (recorded {report.created_at})"

    if submitted:
        custom_sizes, errors = parse_size_list(custom, 1, MAX_N_OPTIMIZED)
        all_sizes = sorted(set(sizes) | set(custom_sizes))
        if errors:
            st.error("Invalid custom sizes: " + "; ".join(errors), icon=":material/error:")
        elif not all_sizes or not algorithms or not functions:
            st.error("Select at least one input size, one algorithm and one function.", icon=":material/error:")
        else:
            bar = st.progress(0.0, text="Preparing experiments…")
            report = run_benchmark(all_sizes, algorithms, functions, int(repetitions), int(warmup), float(budget),
                                   measure_memory, verify, progress=lambda m, f: bar.progress(f, text=m))
            bar.empty()
            save_report(report, RESULTS_DIR, APP_STEM)
            st.session_state[REPORT_KEY] = report
            st.session_state[SOURCE_KEY] = f"Run in this session ({report.created_at}); saved to results/{APP_STEM}_*.csv"
            st.success("Benchmark completed.", icon=":material/check_circle:")

    report = st.session_state.get(REPORT_KEY)
    if report is None:
        callout("<b>No benchmark loaded.</b> Configure the experiment and press <b>Run benchmark</b> "
                "(the default grid of five sizes × three algorithms × 5 repetitions takes about 2–4 minutes on a "
                "typical laptop), or press <b>Load saved results</b> to view results recorded earlier.", "info")
        _methodology()
        footer()
        return

    render_report(report, st.session_state.get(SOURCE_KEY, ""))
    footer()


def render_report(report, source: str) -> None:
    summary, raw = report.summary, report.raw
    completed = summary[summary["status"] == "Completed"]
    st.caption(f"Source: {source}")

    section_title("Key figures")
    largest = int(completed["n"].max()) if not completed.empty else 0
    at_largest = completed[completed["n"] == largest]
    fastest = at_largest.loc[at_largest["mean_s"].idxmin()] if not at_largest.empty else None
    best_speedup = completed["speedup_vs_traditional"].max()
    skipped = int((summary["status"] != "Completed").sum())
    all_ok = bool(report.correctness["identical"].fillna(True).astype(bool).all()) if not report.correctness.empty else None
    metric_row([
        ("Experiments completed", f"{len(completed)} / {len(summary)}", f"{skipped} skipped or failed", "navy"),
        ("Largest N completed", f"{largest:,}", "all selected algorithms" if len(at_largest) == len(set(summary['algorithm'])) else "some skipped", "purple"),
        ("Fastest at largest N", fastest["algorithm"] if fastest is not None else "—",
         format_seconds(fastest["mean_s"]) + " mean" if fastest is not None else "", "teal"),
        ("Max speedup", f"{best_speedup:.2f}×" if pd.notna(best_speedup) else "—", "vs. Traditional", "navy"),
        ("Output agreement", "Identical" if all_ok else ("Not verified" if all_ok is None else "Mismatch"),
         "across algorithms, every size", "teal", "ok" if all_ok else ("" if all_ok is None else "bad")),
    ])

    section_title("Summary statistics")
    columns = ["algorithm", "n", "status", "mean_s", "median_s", "min_s", "max_s", "std_s", "peak_memory_mib",
               "speedup_vs_traditional", "time_reduction_pct", "empirical_exponent", "note"]
    table = summary[[c for c in columns if c in summary]].rename(columns={
        "algorithm": "Algorithm", "n": "N", "status": "Status", "mean_s": "Mean (s)", "median_s": "Median (s)",
        "min_s": "Min (s)", "max_s": "Max (s)", "std_s": "Std dev (s)", "peak_memory_mib": "Peak memory (MiB)",
        "speedup_vs_traditional": "Speedup (×)", "time_reduction_pct": "Time reduction (%)",
        "empirical_exponent": "Empirical exponent", "note": "Note"})
    fmt6 = st.column_config.NumberColumn(format="%.6f")
    st.dataframe(table, hide_index=True, width="stretch", column_config={
        "N": st.column_config.NumberColumn(format="localized"), "Mean (s)": fmt6, "Median (s)": fmt6,
        "Min (s)": fmt6, "Max (s)": fmt6, "Std dev (s)": st.column_config.NumberColumn(format="%.2e"),
        "Peak memory (MiB)": st.column_config.NumberColumn(format="%.3f"),
        "Speedup (×)": st.column_config.NumberColumn(format="%.2f"),
        "Time reduction (%)": st.column_config.NumberColumn(format="%.1f"),
        "Empirical exponent": st.column_config.NumberColumn(format="%.2f")})
    if skipped:
        st.warning("Rows marked **Skipped** were not executed because their projected running time exceeded the "
                   "time budget; no values are reported for them.", icon=":material/skip_next:")

    d1, d2, d3, d4 = st.columns(4)
    d1.download_button("Summary (CSV)", dataframe_to_csv_bytes(summary), "sievelab_benchmark_summary.csv",
                       "text/csv", icon=":material/download:", width="stretch")
    d2.download_button("Raw timings (CSV)", dataframe_to_csv_bytes(raw), "sievelab_benchmark_raw_timings.csv",
                       "text/csv", icon=":material/download:", width="stretch")
    d3.download_button("Correctness (CSV)", dataframe_to_csv_bytes(report.correctness),
                       "sievelab_benchmark_correctness.csv", "text/csv", icon=":material/download:", width="stretch")
    if not completed.empty:
        d4.download_button("Static chart (PNG)", charts.matplotlib_summary_png(summary), "sievelab_benchmark.png",
                           "image/png", icon=":material/image:", width="stretch")
    st.caption("Each interactive chart can also be saved as a PNG with the camera icon in its toolbar.")

    if completed.empty:
        return

    section_title("Visual analysis")
    s1, s2, _ = st.columns([1, 1, 3])
    log_x = s1.toggle("Logarithmic N axis", value=True)
    log_y = s2.toggle("Logarithmic value axis", value=True)
    tabs = st.tabs(["Time vs. N", "Memory vs. N", "Speedup", "Time reduction", "Scalability",
                    "Distribution", "Theoretical growth"])
    with tabs[0]:
        st.plotly_chart(charts.time_vs_size(summary, log_x, log_y), width="stretch",
                        config=charts.plotly_config("time_vs_size"))
        st.caption("Points are mean times; error bars show ±1 sample standard deviation over the repetitions.")
    with tabs[1]:
        st.plotly_chart(charts.memory_vs_size(summary, log_x, log_y), width="stretch",
                        config=charts.plotly_config("memory_vs_size"))
        st.caption("Peak bytes allocated through Python's allocator during the call (tracemalloc), "
                   "measured in a separate run. Includes output arrays and auxiliary arrays.")
    with tabs[2]:
        if completed["speedup_vs_traditional"].notna().any():
            st.plotly_chart(charts.speedup_chart(summary), width="stretch", config=charts.plotly_config("speedup"))
        else:
            st.info("Speedup requires the Traditional baseline to be completed for at least one size.")
    with tabs[3]:
        if completed["time_reduction_pct"].notna().any():
            st.plotly_chart(charts.reduction_chart(summary), width="stretch",
                            config=charts.plotly_config("time_reduction"))
        else:
            st.info("Time reduction requires the Traditional baseline to be completed for at least one size.")
    with tabs[4]:
        st.plotly_chart(charts.scalability_chart(summary, log_x), width="stretch",
                        config=charts.plotly_config("scalability"))
        exponents = completed.pivot_table(index="n", columns="algorithm", values="empirical_exponent")
        st.markdown("**Empirical growth exponent** between consecutive sizes (≈1 for linear growth):")
        st.dataframe(exponents.round(3), width="stretch")
    with tabs[5]:
        if raw is not None and not raw.empty:
            n_choice = st.selectbox("Input size", sorted(raw["n"].unique()), index=len(raw["n"].unique()) - 1,
                                    format_func=lambda n: f"{int(n):,}")
            st.plotly_chart(charts.distribution_chart(raw, int(n_choice)), width="stretch",
                            config=charts.plotly_config("time_distribution"))
    with tabs[6]:
        st.plotly_chart(charts.theoretical_growth_chart(max(largest, 1000), log_y), width="stretch",
                        config=charts.plotly_config("theoretical_growth"))
        st.caption("Pure functions of N (no measurement): N√N, N·ln ln N and N, each divided by its value at N = 10.")

    section_title("Correctness across algorithms")
    st.dataframe(report.correctness, hide_index=True, width="stretch")

    section_title("Experimental configuration and system")
    k1, k2 = st.columns(2)
    with k1:
        st.json(report.config, expanded=True)
    with k2:
        st.dataframe(pd.DataFrame(list(report.system.items()), columns=["Property", "Value"]),
                     hide_index=True, width="stretch")
    _methodology()


def _methodology() -> None:
    with st.expander("Fair-benchmarking methodology", icon=":material/rule:"):
        st.markdown(
            "- **Identical inputs:** every algorithm receives the same N and the same set of requested functions.\n"
            "- **Warm-up runs** are executed and discarded before timing.\n"
            "- **Timer:** `time.perf_counter()` around the algorithm call only; the garbage collector is disabled "
            "during the timed call (as `timeit` does) and a full collection runs between calls.\n"
            "- **Excluded:** table construction, chart rendering, CSV export and correctness checks.\n"
            "- **Memory** is measured with `tracemalloc` in a *separate* run so its overhead never affects timing.\n"
            "- **No caching:** every repetition recomputes from scratch.\n"
            "- **Long runs:** an experiment whose projected time (power-law extrapolation from the previous size) "
            "exceeds the budget is skipped and labelled — never estimated.\n"
            "- **Statistics:** mean, median, min, max and sample standard deviation over the repetitions; "
            "speedup and time reduction use mean times.\n"
            "- **Reproducibility:** software and hardware information is recorded with every run."
        )
