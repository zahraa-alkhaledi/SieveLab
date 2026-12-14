"""
Execution-time measurement.

Methodology (applied identically to every algorithm):

* ``time.perf_counter()`` — the highest-resolution monotonic clock available.
* Warm-up runs are executed and discarded before timing (they load code paths,
  allocate interpreter caches and stabilise CPU frequency scaling).
* The garbage collector is disabled during each timed call (as ``timeit`` does)
  so that collection pauses triggered by unrelated objects do not add noise;
  it is re-enabled and a full collection is run between repetitions.
* Only the algorithm call is inside the timed region: no table building,
  plotting, CSV export or result comparison is measured.
* Every repetition recomputes from scratch; nothing is cached.
"""

from __future__ import annotations

import gc
import statistics
import time
from dataclasses import dataclass
from typing import Callable, Iterable

AlgorithmCallable = Callable[[int, Iterable[str] | None], object]


@dataclass
class TimingStats:
    """Descriptive statistics of repeated timings (seconds)."""

    times: list[float]

    @property
    def mean(self) -> float:
        return statistics.fmean(self.times)

    @property
    def median(self) -> float:
        return statistics.median(self.times)

    @property
    def minimum(self) -> float:
        return min(self.times)

    @property
    def maximum(self) -> float:
        return max(self.times)

    @property
    def std(self) -> float:
        """Sample standard deviation (0 when only one repetition)."""
        return statistics.stdev(self.times) if len(self.times) > 1 else 0.0

    def as_dict(self) -> dict[str, float]:
        return {
            "mean_s": self.mean,
            "median_s": self.median,
            "min_s": self.minimum,
            "max_s": self.maximum,
            "std_s": self.std,
        }


def time_once(algorithm: AlgorithmCallable, n_max: int, functions: Iterable[str] | None) -> float:
    """Time a single call of ``algorithm(n_max, functions)``; the result is discarded."""
    gc.collect()
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        start = time.perf_counter()
        result = algorithm(n_max, functions)
        elapsed = time.perf_counter() - start
    finally:
        if gc_was_enabled:
            gc.enable()
    del result
    return elapsed


def measure_execution_time(
    algorithm: AlgorithmCallable,
    n_max: int,
    functions: Iterable[str] | None = None,
    repetitions: int = 5,
    warmup: int = 1,
    on_repetition: Callable[[int, float], None] | None = None,
) -> TimingStats:
    """Run ``warmup`` discarded calls, then ``repetitions`` timed calls.

    Args:
        on_repetition: optional callback ``(index, seconds)`` for progress reporting.
    """
    if repetitions < 1:
        raise ValueError("repetitions must be >= 1")
    functions = list(functions) if functions is not None else None
    for _ in range(max(0, warmup)):
        time_once(algorithm, n_max, functions)
    times: list[float] = []
    for index in range(repetitions):
        elapsed = time_once(algorithm, n_max, functions)
        times.append(elapsed)
        if on_repetition is not None:
            on_repetition(index, elapsed)
    return TimingStats(times)


def project_time(known_n: int, known_seconds: float, target_n: int, exponent: float) -> float:
    """Extrapolate a running time with a power law t(N) ~ N^exponent."""
    if known_n <= 0:
        return float("inf")
    return known_seconds * (target_n / known_n) ** exponent


def timed_call(algorithm: AlgorithmCallable, n_max: int, functions: Iterable[str] | None):
    """Run the algorithm once and return ``(result, seconds)`` (GC disabled while timing)."""
    functions = list(functions) if functions is not None else None
    gc.collect()
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        start = time.perf_counter()
        result = algorithm(n_max, functions)
        elapsed = time.perf_counter() - start
    finally:
        if gc_was_enabled:
            gc.enable()
    return result, elapsed
