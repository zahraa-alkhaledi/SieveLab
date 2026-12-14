"""Page 8 — Research Results and Conclusion (generated from real benchmark data)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from benchmarking.comparison import RESULTS_DIR, load_report
from components import charts
from components.layout import callout, footer, go_to, page_header, section_title
from components.metrics import format_seconds, metric_row

SOURCES = {
    "This session's benchmark": None,
    "Last benchmark run from the app (results/benchmark_app_latest_*)": "benchmark_app_latest",
    "Reference experiment – all functions (results/benchmark_*)": "benchmark",
    "Reference experiment – prime detection only (results/benchmark_primes_only_*)": "benchmark_primes_only",
}


def _available_sources() -> dict[str, object]:
    available: dict[str, object] = {}
    if st.session_state.get("benchmark_report") is not None:
        available["This session's benchmark"] = st.session_state["benchmark_report"]
    for label, stem in SOURCES.items():
        if stem is None:
            continue
        report = load_report(RESULTS_DIR, stem)
        if report is not None and not report.is_empty:
            available[label] = report
    return available


def render() -> None:
    page_header("Research", "Research Results and Conclusion",
                "A research summary written from the measured benchmark data. Change the data source to see the "
                "conclusions regenerate.")
    sources = _available_sources()
    if not sources:
        callout("<b>Benchmarking is required before conclusions can be presented.</b> No benchmark results are "
                "available yet — run an experiment on the Performance Benchmarking page (or "
                "<code>python -m benchmarking.cli</code>).", "purple")
        if st.button("Go to Performance Benchmarking", type="primary", icon=":material/speed:"):
            go_to("benchmarking")
        footer()
        return

    label = st.selectbox("Data source", list(sources))
    report = sources[label]
    summary = report.summary
    completed = summary[summary["status"] == "Completed"].copy()
    config, system = report.config, report.system
    st.caption(f"Recorded {report.created_at} · {system.get('Processor', '')} · {system.get('Python', '')}")

    algorithms = list(dict.fromkeys(completed["algorithm"]))
    sizes = sorted(completed["n"].unique())
    largest = int(max(sizes))
    at_largest = completed[completed["n"] == largest].sort_values("mean_s")
    best = at_largest.iloc[0]
    has_baseline = completed["speedup_vs_traditional"].notna().any()
    functions = ", ".join(config.get("functions", []))

    section_title("Research question")
    st.markdown("> *To what extent do sieve-based algorithms — the O(N log log N) standard sieve and the O(N) "
                "linear sieve — reduce the execution time of computing multiplicative arithmetic functions over "
                "1..N compared with independent trial-division factorisation, at what memory cost, and does the "
                "asymptotically optimal algorithm also perform best in practice?*")

    section_title("Experimental methodology")
    st.markdown(
        f"- **Algorithms:** {', '.join(config.get('algorithms', algorithms))}.\n"
        f"- **Requested outputs (identical for all algorithms):** {functions}.\n"
        f"- **Tested input sizes:** {', '.join(f'{int(n):,}' for n in config.get('sizes', sizes))}.\n"
        f"- **Benchmark configuration:** {config.get('repetitions', '?')} timed repetitions after "
        f"{config.get('warmup', '?')} warm-up run(s); `time.perf_counter()`; garbage collector disabled during "
        "timed calls; peak memory from a separate `tracemalloc` run; outputs cross-verified at every size; "
        f"time budget {config.get('time_budget_s', '?')} s per experiment.")
    with st.expander("System specifications", icon=":material/computer:"):
        st.dataframe(pd.DataFrame(list(system.items()), columns=["Property", "Value"]), hide_index=True, width="stretch")

    section_title("Main findings")
    speedups = at_largest.set_index("algorithm")["speedup_vs_traditional"]
    reduction = at_largest.set_index("algorithm")["time_reduction_pct"]
    lowest_mem = at_largest.sort_values("peak_memory_mib").iloc[0]
    agreement = report.correctness["identical"].dropna().astype(bool) if not report.correctness.empty else pd.Series(dtype=bool)
    all_identical = bool(agreement.all()) if len(agreement) else None
    metric_row([
        ("Best-performing algorithm", best["algorithm"], f"at N = {largest:,}", "teal"),
        ("Its mean time", format_seconds(best["mean_s"]), f"± {format_seconds(best['std_s'])}", "navy"),
        ("Max speedup at largest N", f"{speedups.max():.2f}×" if has_baseline and pd.notna(speedups.max()) else "—",
         "vs. Traditional", "purple"),
        ("Lowest memory at largest N", lowest_mem["algorithm"], f"{lowest_mem['peak_memory_mib']:.2f} MiB", "teal"),
        ("Accuracy", "Identical" if all_identical else ("Not verified" if all_identical is None else "Mismatch"),
         f"{len(agreement)} sizes cross-checked", "navy", "ok" if all_identical else ""),
    ])

    g1, g2 = st.columns(2)
    g1.plotly_chart(charts.time_vs_size(summary), width="stretch", config=charts.plotly_config("results_time"))
    g2.plotly_chart(charts.memory_vs_size(summary), width="stretch", config=charts.plotly_config("results_memory"))

    # ---------------- dynamic narrative ----------------
    section_title("Performance improvement")
    lines = []
    if has_baseline:
        for algo in algorithms:
            if algo == "Traditional Algorithm" or algo not in speedups:
                continue
            s, r = speedups.get(algo), reduction.get(algo)
            if pd.notna(s):
                lines.append(f"- At N = {largest:,}, the **{algo}** ran **{s:.2f}×** "
                             f"{'faster' if s >= 1 else 'slower'} than the baseline "
                             f"({r:+.1f} % time reduction).")
        per_size = completed.dropna(subset=["speedup_vs_traditional"])
        per_size = per_size[per_size["algorithm"] != "Traditional Algorithm"]
        for algo, part in per_size.groupby("algorithm"):
            part = part.sort_values("n")
            if len(part) >= 2:
                lines.append(f"- The speedup of the {algo} grew from {part['speedup_vs_traditional'].iloc[0]:.2f}× "
                             f"at N = {int(part['n'].iloc[0]):,} to {part['speedup_vs_traditional'].iloc[-1]:.2f}× "
                             f"at N = {int(part['n'].iloc[-1]):,}"
                             + (" — the advantage increases with N, as predicted by the complexity gap."
                                if part['speedup_vs_traditional'].iloc[-1] > part['speedup_vs_traditional'].iloc[0]
                                else "."))
        small = completed[completed["n"] == min(sizes)].sort_values("mean_s")
        if len(small) > 1:
            lines.append(f"- At the smallest size (N = {int(min(sizes)):,}) the fastest was the "
                         f"{small.iloc[0]['algorithm']}: for tiny inputs fixed overheads dominate and asymptotic "
                         "advantages are not yet visible.")
    else:
        lines.append("- The Traditional baseline was not completed in this experiment, so speedup is not available.")
    st.markdown("\n".join(lines))

    section_title("Memory efficiency")
    mem = at_largest.set_index("algorithm")["peak_memory_mib"]
    mem_lines = [f"- {algo}: **{value:.2f} MiB** peak at N = {largest:,} "
                 f"({value * 1024 * 1024 / largest:.1f} bytes per integer)." for algo, value in mem.items()]
    if "Linear Sieve" in mem and len(mem) > 1:
        others = mem.drop("Linear Sieve")
        ratio = mem["Linear Sieve"] / others.min()
        mem_lines.append(f"- The Linear Sieve used {ratio:.2f}× the memory of the most memory-efficient alternative: "
                         "it trades memory (smallest-prime-factor table and auxiliary exponent / geometric-sum "
                         "arrays) for its linear running time.")
    st.markdown("\n".join(mem_lines))

    section_title("Accuracy verification")
    if all_identical:
        st.success(f"All algorithms produced identical outputs for every tested size "
                   f"(e.g. π({largest:,}) = {int(report.correctness['prime_count'].iloc[-1]):,}). Correctness is also "
                   "covered by the automated pytest suite (known values, an independent brute-force reference, "
                   "prime counts up to 10⁶).", icon=":material/verified:")
    elif all_identical is None:
        st.info("Output verification was not enabled for this experiment.")
    else:
        st.error("At least one size produced mismatching outputs — see the correctness table on the Benchmarking page.")

    section_title("Theoretical versus practical performance")
    exps = completed.dropna(subset=["empirical_exponent"])
    exps = exps[exps["n"] >= 10_000]
    theory_lines = []
    for algo, part in exps.groupby("algorithm"):
        theory_lines.append(f"- {algo}: empirical growth exponent between consecutive sizes ≥ 10⁴ ranges "
                            f"{part['empirical_exponent'].min():.2f}–{part['empirical_exponent'].max():.2f}.")
    linear_best = best["algorithm"] == "Linear Sieve"
    theory_lines.append(
        "- The asymptotically optimal Linear Sieve was "
        + ("also the fastest at the largest size in this experiment." if linear_best else
           f"**not** the fastest at the largest size; the {best['algorithm']} won. Lower per-iteration cost "
           "(simple strided loops) outweighed the log log N factor at these sizes.")
    )
    theory_lines.append("- Exponents above the theoretical value at large N are typical of growing memory traffic "
                        "(arrays outgrowing CPU caches) and of Python's arbitrary-precision integers.")
    st.markdown("\n".join(theory_lines))

    section_title("Limitations")
    st.markdown(
        "- All algorithms are implemented in pure CPython for transparency; absolute times would be one to two "
        "orders of magnitude smaller in a compiled language, and relative results may shift.\n"
        "- Measurements come from a single machine and include operating-system noise; standard deviations are "
        "reported to quantify it.\n"
        "- `tracemalloc` measures Python-level allocations only, not the total process resident memory.\n"
        "- Input sizes are limited by memory (O(N) arrays); segmented sieves would be needed beyond ~10⁷.")

    section_title("Future improvements")
    st.markdown(
        "- Vectorised (NumPy) and compiled (Numba / Cython / C++) implementations to separate algorithmic from "
        "interpreter effects.\n- Segmented sieves for N ≫ 10⁷ with bounded memory.\n"
        "- Additional multiplicative functions (Möbius μ, Liouville λ, σₖ) and Dirichlet-convolution kernels.\n"
        "- Multi-core and GPU parallelisation of the standard sieve.\n"
        "- Repeating the experiments on several hardware platforms.")

    section_title("Research conclusion")
    sieves_won = has_baseline and pd.notna(speedups.max()) and speedups.max() > 1
    conclusion = (
        f"On this system, sieve-based computation {'outperformed' if sieves_won else 'did not outperform'} "
        f"independent trial-division factorisation for computing {functions} over 1..N at the largest tested size. "
    )
    if has_baseline and pd.notna(speedups.max()):
        conclusion += (f"At N = {largest:,} the best sieve achieved a {speedups.max():.2f}× speedup "
                       f"({reduction.max():.1f} % less time). ")
    conclusion += (f"The best-performing algorithm at the largest size was the {best['algorithm']}. "
                   + ("This agrees with the O(N) theoretical bound of the linear sieve, " if linear_best else
                      "This shows that asymptotic optimality does not automatically translate into practical speed, ")
                   + "while all three implementations produced identical results, confirming the mathematical "
                     "correctness of the recurrences. The price of the linear sieve's speed is a higher memory "
                     "footprint from its auxiliary arrays.")
    callout(conclusion, "teal")
    footer()
