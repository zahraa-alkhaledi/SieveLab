"""
Peak memory measurement with :mod:`tracemalloc`.

``tracemalloc`` hooks every Python memory allocation, which slows execution
down considerably; memory is therefore measured in a *separate* run from the
timing runs so that the instrumentation overhead never contaminates the
execution-time statistics.

The reported value is the peak number of bytes allocated through Python's
allocators *during the call* (traced from a reset baseline), i.e. the
algorithm's working set including its output arrays.  It does not include
memory held by the interpreter before the call.
"""

from __future__ import annotations

import gc
import tracemalloc
from typing import Callable, Iterable


def measure_peak_memory(
    algorithm: Callable[[int, Iterable[str] | None], object],
    n_max: int,
    functions: Iterable[str] | None = None,
    keep_result: bool = False,
) -> tuple[int, object | None]:
    """Return ``(peak_bytes, result_or_None)`` for one traced call."""
    functions = list(functions) if functions is not None else None
    gc.collect()
    already_tracing = tracemalloc.is_tracing()
    if not already_tracing:
        tracemalloc.start()
    tracemalloc.reset_peak()
    baseline, _ = tracemalloc.get_traced_memory()
    try:
        result = algorithm(n_max, functions)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        if not already_tracing:
            tracemalloc.stop()
    peak_bytes = max(0, peak - baseline)
    if keep_result:
        return peak_bytes, result
    del result
    return peak_bytes, None


def bytes_to_mb(value: float) -> float:
    """Convert bytes to mebibytes (MiB, 1 MiB = 1,048,576 bytes)."""
    return value / (1024 * 1024)


def format_bytes(value: float) -> str:
    """Human-readable size string."""
    for unit in ("B", "KiB", "MiB", "GiB"):
        if abs(value) < 1024 or unit == "GiB":
            return f"{value:,.0f} {unit}" if unit == "B" else f"{value:,.2f} {unit}"
        value /= 1024
    return f"{value:.2f} GiB"
