"""Page 3 — Algorithm Comparison (all algorithms, same N, same functions)."""

from __future__ import annotations

import math

import streamlit as st

from algorithms import ALGORITHMS, FUNCTION_LABELS, PHI, PRIME, SIGMA, TAU
from benchmarking.comparison import compare_algorithms
from components.charts import comparison_bar, plotly_config
from components.layout import callout, footer, page_header, section_title
from components.metrics import format_seconds, metric_row
from utils.export import dataframe_to_csv_bytes
from utils.validation import MAX_N_OPTIMIZED, MAX_N_TRADITIONAL, TRADITIONAL_WARNING_N, parse_positive_int

STATE_KEY = "comparison_outcome"


def render() -> None:
    page_header("Computation", "Algorithm Comparison",
                "Run the three algorithms on the same input size and the same requested functions, verify that "
                "their outputs are identical, and compare measured time, memory and scalability.")

    with st.form("comparison_form", border=True):
        c1, c2, c3, c4 = st.columns([1, 2, 1, 1])
        n_text = c1.text_input("Input size N", value="100000")
        functions = c2.multiselect("Arithmetic functions", [PRIME, PHI, TAU, SIGMA], default=[PRIME, PHI, TAU, SIGMA],
                                   format_func=lambda f: FUNCTION_LABELS[f])
        repetitions = c3.number_input("Timed repetitions", 1, 20, 3)
        warmup = c4.number_input("Warm-up runs", 0, 5, 1)
        o1, o2 = st.columns([3, 1])
        include_traditional = o1.checkbox(
            "Include the Traditional baseline (required for speedup and time-reduction metrics)", value=True)
        submitted = o2.form_submit_button("Run comparison", type="primary", icon=":material/compare_arrows:",
                                          width="stretch")

    if submitted:
        limit = MAX_N_TRADITIONAL if include_traditional else MAX_N_OPTIMIZED
        n_max, error = parse_positive_int(n_text, 1, limit)
        if error:
            st.error(f"Invalid input size: {error}", icon=":material/error:")
        elif not functions:
            st.error("Select at least one arithmetic function.", icon=":material/error:")
        else:
            if include_traditional and n_max > TRADITIONAL_WARNING_N:
                st.info(f"The baseline is O(N√N); at N = {n_max:,} this comparison may take a minute or more.",
                        icon=":material/hourglass_top:")
            keys = ["traditional", "standard", "linear"] if include_traditional else ["standard", "linear"]
            bar = st.progress(0.0, text="Starting…")
            outcome = compare_algorithms(n_max, functions, keys, int(repetitions), int(warmup),
                                         progress=lambda msg, frac: bar.progress(frac, text=msg))
            bar.empty()
            st.session_state[STATE_KEY] = outcome

    outcome = st.session_state.get(STATE_KEY)
    if outcome is None:
        callout("<b>No comparison yet.</b> Choose N and press <b>Run comparison</b>. Each algorithm is timed "
                "after warm-up runs, its memory is measured in a separate tracemalloc run, and an additional run "
                "at N/10 estimates the empirical growth exponent.", "info")
        footer()
        return

    table = outcome.table
    fastest = ALGORITHMS[outcome.fastest_key].name
    has_baseline = "Speedup (×)" in table
    linear_row = table[table["key"] == "linear"]

    section_title(f"Results for N = {outcome.n_max:,}")
    best_speedup = table.loc[table["key"] != "traditional", "Speedup (×)"].max() if has_baseline else float("nan")
    lowest_memory = table.loc[table["Peak memory (MiB)"].idxmin(), "Algorithm"]
    metric_row([
        ("Fastest (measured)", fastest, format_seconds(table["Mean time (s)"].min()) + " mean", "teal"),
        ("Best speedup", f"{best_speedup:.2f}×" if not math.isnan(best_speedup) else "—", "vs. Traditional", "navy"),
        ("Lowest peak memory", lowest_memory, f"{table['Peak memory (MiB)'].min():.2f} MiB", "purple"),
        ("Correctness", "Identical" if outcome.identical else "Mismatch", f"{len(table)} algorithms compared",
         "teal", "ok" if outcome.identical else "bad"),
    ])

    if fastest != ALGORITHMS["linear"].name and not linear_row.empty:
        st.info(f"On this run the **{fastest}** was faster than the Linear Sieve, despite the Linear Sieve's better "
                "asymptotic bound. Constant factors (inner-loop work per step, interpreter overhead, memory traffic "
                "of auxiliary arrays) decide practical speed at finite N. This is a measured result, not an "
                "assumption.", icon=":material/lightbulb:")

    section_title("Comparison table")
    display = table.drop(columns=["key"]).copy()
    column_config = {
        "Mean time (s)": st.column_config.NumberColumn(format="%.6f"),
        "Median time (s)": st.column_config.NumberColumn(format="%.6f"),
        "Min time (s)": st.column_config.NumberColumn(format="%.6f"),
        "Std (s)": st.column_config.NumberColumn(format="%.2e"),
        "Peak memory (MiB)": st.column_config.NumberColumn(format="%.3f"),
        "Empirical exponent": st.column_config.NumberColumn(format="%.2f",
                                                            help="Slope of log t vs log N between N/10 and N."),
        "Speedup (×)": st.column_config.NumberColumn(format="%.2f"),
        "Time reduction (%)": st.column_config.NumberColumn(format="%.1f"),
    }
    st.dataframe(display, hide_index=True, width="stretch", column_config=column_config)
    st.download_button("Download comparison (CSV)", dataframe_to_csv_bytes(display),
                       file_name=f"sievelab_comparison_N{outcome.n_max}.csv", mime="text/csv",
                       icon=":material/download:")
    st.latex(r"\text{Speedup} = \frac{T_{\text{traditional}}}{T_{\text{optimised}}} \qquad "
             r"\text{Time reduction (\%)} = \frac{T_{\text{traditional}} - T_{\text{optimised}}}{T_{\text{traditional}}}\times 100")

    section_title("Charts")
    g1, g2 = st.columns(2)
    g1.plotly_chart(comparison_bar(table, "Mean time (s)", "Mean execution time", "Seconds", ".4f"),
                    width="stretch", config=plotly_config("comparison_time"))
    g2.plotly_chart(comparison_bar(table, "Peak memory (MiB)", "Peak allocated memory", "MiB", ".2f"),
                    width="stretch", config=plotly_config("comparison_memory"))
    if has_baseline:
        g3, g4 = st.columns(2)
        g3.plotly_chart(comparison_bar(table, "Speedup (×)", "Speedup vs. Traditional", "×", ".2f"),
                        width="stretch", config=plotly_config("comparison_speedup"))
        g4.plotly_chart(comparison_bar(table, "Time reduction (%)", "Execution-time reduction", "%", ".1f"),
                        width="stretch", config=plotly_config("comparison_reduction"))

    section_title("Correctness verification")
    if outcome.identical:
        st.success(f"All {len(table)} algorithms produced identical prime flags and identical values for every "
                   f"requested function on all {outcome.n_max:,} integers (π(N) = {int(table['Prime count'].iloc[0]):,}).",
                   icon=":material/verified:")
    else:
        st.error("The algorithms disagree:\n\n" + "\n".join(f"- {m}" for m in outcome.mismatch_messages),
                 icon=":material/error:")

    section_title("Theoretical vs. empirical scalability")
    st.markdown(
        "The **empirical exponent** is the slope $\\hat{k} = \\dfrac{\\log(t_N / t_{N/10})}{\\log 10}$, measured "
        "between N/10 and N. An O(N) algorithm should give $\\hat{k}\\approx 1$, O(N log log N) slightly above 1, "
        "and O(N√N) close to 1.5 (the √n cost only applies to integers with a large prime factor, so the "
        "practical exponent of the baseline is usually somewhat below 1.5 for moderate N). Very small N "
        "is dominated by fixed overheads, so exponents are only meaningful for N ≳ 10⁴."
    )
    st.dataframe(table[["Algorithm", "Time complexity", "Space complexity", "Empirical exponent"]],
                 hide_index=True, width="stretch",
                 column_config={"Empirical exponent": st.column_config.NumberColumn(format="%.2f")})
    footer()
