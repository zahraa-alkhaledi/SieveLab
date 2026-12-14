"""
Command-line benchmark runner (no GUI involved, so no rendering overhead).

Examples (from the project folder, with the virtual environment activated):

    python -m benchmarking.cli
    python -m benchmarking.cli --sizes 100 1000 10000 --repetitions 5
    python -m benchmarking.cli --functions prime --stem benchmark_primes_only

Results are written to the ``results/`` folder and are picked up automatically
by the "Research Results" page of the application.
"""

from __future__ import annotations

import argparse
import sys
import time

from algorithms.arithmetic_functions import ALL_FUNCTIONS

from .comparison import DEFAULT_SIZES, RESULTS_DIR, run_benchmark, save_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SieveLab benchmark runner")
    parser.add_argument("--sizes", type=int, nargs="+", default=DEFAULT_SIZES)
    parser.add_argument("--algorithms", nargs="+", default=["traditional", "standard", "linear"],
                        choices=["traditional", "standard", "linear"])
    parser.add_argument("--functions", nargs="+", default=list(ALL_FUNCTIONS), choices=list(ALL_FUNCTIONS))
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--budget", type=float, default=600.0,
                        help="maximum projected seconds per experiment before it is skipped")
    parser.add_argument("--stem", default="benchmark", help="file name prefix inside results/")
    args = parser.parse_args(argv)

    started = time.perf_counter()

    def progress(message: str, fraction: float) -> None:
        print(f"[{fraction:6.1%}] {message}", flush=True)

    report = run_benchmark(args.sizes, args.algorithms, args.functions, args.repetitions,
                           args.warmup, args.budget, progress=progress)
    paths = save_report(report, RESULTS_DIR, args.stem)
    print("\nSummary:")
    columns = ["algorithm", "n", "status", "mean_s", "median_s", "std_s", "peak_memory_mib",
               "speedup_vs_traditional", "time_reduction_pct"]
    print(report.summary[[c for c in columns if c in report.summary]].to_string(index=False))
    print("\nCorrectness:")
    print(report.correctness.to_string(index=False))
    print(f"\nFiles written: {', '.join(str(p) for p in paths.values())}")
    print(f"Total wall time: {time.perf_counter() - started:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
