"""
Algorithm comparison and the experimental benchmarking pipeline.

Every number produced here comes from actually executing the algorithms on the
current machine.  Nothing is simulated or hard-coded.
"""

from __future__ import annotations

import json
import math
import os
import platform
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable

import pandas as pd

from algorithms import ALGORITHMS, ArithmeticResult, results_identical
from algorithms.arithmetic_functions import ALL_FUNCTIONS, FUNCTION_SYMBOLS, normalize_functions

from .memory_analysis import bytes_to_mb, measure_peak_memory
from .performance import measure_execution_time, project_time

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
BASELINE_KEY = "traditional"

# Exponents used to project running times when deciding whether to skip a run.
PROJECTION_EXPONENT = {"traditional": 1.5, "standard": 1.1, "linear": 1.05}

DEFAULT_SIZES = [100, 1_000, 10_000, 100_000, 1_000_000]


# --------------------------------------------------------------------------- #
# Metrics
# --------------------------------------------------------------------------- #
def speedup(baseline_time: float, optimized_time: float) -> float:
    """Speedup = Traditional Time / Optimized Time."""
    if optimized_time <= 0:
        return float("nan")
    return baseline_time / optimized_time


def time_reduction(baseline_time: float, optimized_time: float) -> float:
    """Time Reduction (%) = (Traditional - Optimized) / Traditional * 100."""
    if baseline_time <= 0:
        return float("nan")
    return (baseline_time - optimized_time) / baseline_time * 100.0


def empirical_exponent(n1: int, t1: float, n2: int, t2: float) -> float:
    """Slope of log(t) versus log(N) between two measurements (≈ growth order)."""
    if n1 <= 0 or n2 <= 0 or t1 <= 0 or t2 <= 0 or n1 == n2:
        return float("nan")
    return math.log(t2 / t1) / math.log(n2 / n1)


# --------------------------------------------------------------------------- #
# System information
# --------------------------------------------------------------------------- #
def system_info() -> dict[str, str]:
    """Collect software and hardware information for reproducibility."""
    info = {
        "Recorded at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Operating system": f"{platform.system()} {platform.release()} ({platform.version()})",
        "Machine": platform.machine(),
        "Processor": platform.processor() or "unknown",
        "Logical CPU cores": str(os.cpu_count()),
        "Python": f"{platform.python_implementation()} {platform.python_version()}",
        "Python build": " ".join(platform.python_build()),
    }
    try:
        import psutil

        info["Physical CPU cores"] = str(psutil.cpu_count(logical=False))
        info["Total RAM"] = f"{psutil.virtual_memory().total / 1024**3:.1f} GiB"
        freq = psutil.cpu_freq()
        if freq and freq.max:
            info["CPU max frequency"] = f"{freq.max:.0f} MHz"
    except Exception:  # psutil is optional
        pass
    for module_name in ("numpy", "pandas", "plotly", "streamlit"):
        module = sys.modules.get(module_name)
        if module is None:
            try:
                module = __import__(module_name)
            except Exception:
                continue
        info[f"{module_name} version"] = getattr(module, "__version__", "unknown")
    info["Timer"] = "time.perf_counter()"
    info["Timer resolution"] = f"{time.get_clock_info('perf_counter').resolution:.1e} s"
    return info


# --------------------------------------------------------------------------- #
# Single-size comparison (Algorithm Comparison page)
# --------------------------------------------------------------------------- #
@dataclass
class ComparisonOutcome:
    n_max: int
    functions: list[str]
    table: pd.DataFrame
    identical: bool
    mismatch_messages: list[str]
    fastest_key: str | None
    skipped: dict[str, str] = field(default_factory=dict)


def compare_algorithms(
    n_max: int,
    functions: Iterable[str] | None,
    keys: Iterable[str] = ("traditional", "standard", "linear"),
    repetitions: int = 3,
    warmup: int = 1,
    scalability_divisor: int = 10,
    progress: Callable[[str, float], None] | None = None,
) -> ComparisonOutcome:
    """Run the selected algorithms on the same input and compare them.

    For each algorithm: timing statistics (``repetitions`` runs after
    ``warmup``), a separate traced run for peak memory, and an additional timed
    run at ``n_max // scalability_divisor`` to estimate the empirical growth
    exponent (scalability).
    """
    requested = [f for f in ALL_FUNCTIONS if f in normalize_functions(functions)]
    keys = list(keys)
    rows: list[dict] = []
    results: dict[str, ArithmeticResult] = {}
    total_steps = len(keys) * 3
    step = 0

    def report(message: str) -> None:
        nonlocal step
        step += 1
        if progress:
            progress(message, min(step / total_steps, 1.0))

    for key in keys:
        spec = ALGORITHMS[key]
        report(f"Timing {spec.name} (N = {n_max:,}, {repetitions} runs)…")
        stats = measure_execution_time(spec.function, n_max, requested, repetitions, warmup)
        report(f"Measuring peak memory of {spec.name}…")
        peak, result = measure_peak_memory(spec.function, n_max, requested, keep_result=True)
        results[key] = result
        small_n = max(1, n_max // scalability_divisor)
        report(f"Scalability run of {spec.name} at N = {small_n:,}…")
        exponent = float("nan")
        if small_n >= 100 and small_n < n_max:
            small_stats = measure_execution_time(spec.function, small_n, requested, 1, 1)
            exponent = empirical_exponent(small_n, small_stats.median, n_max, stats.median)
        rows.append({
            "key": key,
            "Algorithm": spec.name,
            "Mean time (s)": stats.mean,
            "Median time (s)": stats.median,
            "Min time (s)": stats.minimum,
            "Std (s)": stats.std,
            "Peak memory (MiB)": bytes_to_mb(peak),
            "Time complexity": spec.time_complexity,
            "Space complexity": spec.space_complexity,
            "Empirical exponent": exponent,
            "Prime count": result.prime_count,
        })

    table = pd.DataFrame(rows)
    # correctness: compare every algorithm with the first one
    identical = True
    messages: list[str] = []
    reference_key = keys[0]
    correctness: dict[str, str] = {reference_key: "Reference"}
    for key in keys[1:]:
        same, msgs = results_identical(results[reference_key], results[key])
        correctness[key] = "Identical" if same else "MISMATCH"
        if not same:
            identical = False
            messages.extend(f"{ALGORITHMS[key].name}: {m}" for m in msgs)
    if len(keys) > 1:
        table["Result correctness"] = [
            "Identical" if identical else correctness[k] for k in table["key"]
        ]
    else:
        table["Result correctness"] = ["Not compared"]
    results.clear()

    if BASELINE_KEY in keys:
        base = float(table.loc[table["key"] == BASELINE_KEY, "Mean time (s)"].iloc[0])
        table["Speedup (×)"] = [speedup(base, t) for t in table["Mean time (s)"]]
        table["Time reduction (%)"] = [time_reduction(base, t) for t in table["Mean time (s)"]]
    fastest_key = str(table.loc[table["Mean time (s)"].idxmin(), "key"]) if len(table) else None
    return ComparisonOutcome(n_max, requested, table, identical, messages, fastest_key)


# --------------------------------------------------------------------------- #
# Multi-size benchmark (Performance Benchmarking page)
# --------------------------------------------------------------------------- #
@dataclass
class BenchmarkReport:
    summary: pd.DataFrame          # one row per (algorithm, size)
    raw: pd.DataFrame              # one row per individual timed repetition
    config: dict
    system: dict[str, str]
    correctness: pd.DataFrame      # one row per size
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    @property
    def is_empty(self) -> bool:
        return self.summary.empty or self.summary["status"].eq("Completed").sum() == 0


def run_benchmark(
    sizes: Iterable[int],
    keys: Iterable[str] = ("traditional", "standard", "linear"),
    functions: Iterable[str] | None = None,
    repetitions: int = 5,
    warmup: int = 1,
    time_budget_s: float = 120.0,
    measure_memory: bool = True,
    verify: bool = True,
    progress: Callable[[str, float], None] | None = None,
) -> BenchmarkReport:
    """Run the complete experiment grid sizes × algorithms.

    Long-running experiments are handled gracefully: before each experiment
    the total time (warm-up + repetitions) is projected from the previous size
    of the same algorithm using a power law.  If the projection exceeds
    ``time_budget_s`` the experiment is *skipped* and labelled as such — it is
    never estimated or filled in.
    """
    sizes = sorted(set(int(s) for s in sizes))
    keys = list(keys)
    requested = [f for f in ALL_FUNCTIONS if f in normalize_functions(functions)]
    summary_rows: list[dict] = []
    raw_rows: list[dict] = []
    correctness_rows: list[dict] = []
    last_measurement: dict[str, tuple[int, float]] = {}
    total = len(sizes) * len(keys)
    done = 0

    for n_max in sizes:
        size_results: dict[str, ArithmeticResult] = {}
        for key in keys:
            spec = ALGORITHMS[key]
            done += 1
            fraction = done / total
            base_row = {
                "algorithm_key": key,
                "algorithm": spec.name,
                "n": n_max,
                "functions": "+".join(requested),
                "repetitions": repetitions,
                "warmup": warmup,
            }
            if key in last_measurement:
                prev_n, prev_t = last_measurement[key]
                projected = project_time(prev_n, prev_t, n_max, PROJECTION_EXPONENT[key]) * (repetitions + warmup + 1)
                if projected > time_budget_s:
                    summary_rows.append({
                        **base_row,
                        "status": "Skipped",
                        "note": f"Projected {projected:,.0f} s exceeds the {time_budget_s:,.0f} s budget",
                    })
                    if progress:
                        progress(f"Skipped {spec.name} at N = {n_max:,} (projected {projected:,.0f} s)", fraction)
                    continue
            if progress:
                progress(f"Running {spec.name} at N = {n_max:,} ({repetitions} reps + {warmup} warm-up)…", fraction)
            try:
                stats = measure_execution_time(spec.function, n_max, requested, repetitions, warmup)
            except MemoryError:
                summary_rows.append({**base_row, "status": "Failed", "note": "MemoryError"})
                continue
            for index, seconds in enumerate(stats.times, start=1):
                raw_rows.append({"algorithm_key": key, "algorithm": spec.name, "n": n_max,
                                 "repetition": index, "time_s": seconds})
            peak_mib = float("nan")
            if measure_memory or verify:
                peak, result = measure_peak_memory(spec.function, n_max, requested, keep_result=verify)
                if measure_memory:
                    peak_mib = bytes_to_mb(peak)
                if verify and result is not None:
                    size_results[key] = result
            last_measurement[key] = (n_max, stats.median)
            summary_rows.append({
                **base_row,
                "status": "Completed",
                "note": "",
                **stats.as_dict(),
                "peak_memory_mib": peak_mib,
                "time_per_integer_us": stats.mean / n_max * 1e6,
            })
        # correctness across algorithms at this size
        if verify and len(size_results) >= 2:
            ordered = list(size_results)
            reference = size_results[ordered[0]]
            ok = True
            notes: list[str] = []
            for key in ordered[1:]:
                same, msgs = results_identical(reference, size_results[key])
                ok &= same
                notes.extend(msgs)
            correctness_rows.append({
                "n": n_max,
                "algorithms_compared": ", ".join(ALGORITHMS[k].name for k in ordered),
                "identical": ok,
                "prime_count": reference.prime_count,
                "details": "; ".join(notes) if notes else "All outputs identical",
            })
        elif verify:
            correctness_rows.append({
                "n": n_max, "algorithms_compared": ", ".join(ALGORITHMS[k].name for k in size_results),
                "identical": None, "prime_count": next(iter(size_results.values())).prime_count if size_results else None,
                "details": "Fewer than two algorithms completed; nothing to compare",
            })
        size_results.clear()

    summary = pd.DataFrame(summary_rows)
    summary = _add_relative_metrics(summary)
    config = {
        "sizes": sizes,
        "algorithms": [ALGORITHMS[k].name for k in keys],
        "functions": [FUNCTION_SYMBOLS[f] for f in requested],
        "repetitions": repetitions,
        "warmup": warmup,
        "time_budget_s": time_budget_s,
        "memory_measured_separately": measure_memory,
        "gc_disabled_during_timing": True,
    }
    return BenchmarkReport(summary, pd.DataFrame(raw_rows), config, system_info(), pd.DataFrame(correctness_rows))


def _add_relative_metrics(summary: pd.DataFrame) -> pd.DataFrame:
    """Add speedup and time-reduction columns relative to the traditional baseline."""
    if summary.empty:
        return summary
    for column in ("mean_s", "median_s", "min_s", "max_s", "std_s", "peak_memory_mib", "time_per_integer_us"):
        if column not in summary:
            summary[column] = float("nan")
    summary["speedup_vs_traditional"] = float("nan")
    summary["time_reduction_pct"] = float("nan")
    summary["empirical_exponent"] = float("nan")
    for n_max, group in summary.groupby("n"):
        base = group[(group["algorithm_key"] == BASELINE_KEY) & (group["status"] == "Completed")]
        if base.empty:
            continue
        base_time = float(base["mean_s"].iloc[0])
        for index in group.index:
            if summary.at[index, "status"] == "Completed":
                summary.at[index, "speedup_vs_traditional"] = speedup(base_time, summary.at[index, "mean_s"])
                summary.at[index, "time_reduction_pct"] = time_reduction(base_time, summary.at[index, "mean_s"])
    for key, group in summary[summary["status"] == "Completed"].groupby("algorithm_key"):
        group = group.sort_values("n")
        previous = None
        for index, row in group.iterrows():
            if previous is not None:
                summary.at[index, "empirical_exponent"] = empirical_exponent(
                    previous["n"], previous["mean_s"], row["n"], row["mean_s"])
            previous = row
    return summary


# --------------------------------------------------------------------------- #
# Persistence
# --------------------------------------------------------------------------- #
def save_report(report: BenchmarkReport, directory: Path = RESULTS_DIR, stem: str = "benchmark") -> dict[str, Path]:
    """Write summary, raw timings, correctness and metadata to ``directory``."""
    directory.mkdir(parents=True, exist_ok=True)
    paths = {
        "summary": directory / f"{stem}_summary.csv",
        "raw": directory / f"{stem}_raw_timings.csv",
        "correctness": directory / f"{stem}_correctness.csv",
        "metadata": directory / f"{stem}_metadata.json",
    }
    report.summary.to_csv(paths["summary"], index=False)
    report.raw.to_csv(paths["raw"], index=False)
    report.correctness.to_csv(paths["correctness"], index=False)
    paths["metadata"].write_text(json.dumps({
        "created_at": report.created_at, "config": report.config, "system": report.system,
    }, indent=2), encoding="utf-8")
    return paths


def load_report(directory: Path = RESULTS_DIR, stem: str = "benchmark") -> BenchmarkReport | None:
    """Load a previously saved report, or return ``None`` if none exists."""
    try:
        summary = pd.read_csv(directory / f"{stem}_summary.csv")
        raw = pd.read_csv(directory / f"{stem}_raw_timings.csv")
        correctness = pd.read_csv(directory / f"{stem}_correctness.csv")
        meta = json.loads((directory / f"{stem}_metadata.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError, pd.errors.EmptyDataError):
        return None
    summary["note"] = summary.get("note", pd.Series(dtype=str)).fillna("")
    return BenchmarkReport(summary, raw, meta.get("config", {}), meta.get("system", {}), correctness,
                           created_at=meta.get("created_at", "unknown"))
