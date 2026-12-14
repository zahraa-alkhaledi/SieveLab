"""SieveLab algorithm package: three independent implementations of the same framework."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable

from . import linear_sieve, standard_sieve, traditional
from .arithmetic_functions import (
    ALL_FUNCTIONS,
    FUNCTION_LABELS,
    FUNCTION_SYMBOLS,
    PHI,
    PRIME,
    SIGMA,
    TAU,
    ArithmeticResult,
    results_identical,
)
from .linear_sieve import compute_linear_sieve
from .standard_sieve import compute_standard_sieve
from .traditional import compute_traditional


@dataclass(frozen=True)
class AlgorithmSpec:
    """Metadata and entry point of one algorithm."""

    key: str
    name: str
    function: Callable[[int, Iterable[str] | None], ArithmeticResult]
    time_complexity: str
    space_complexity: str
    color: str


ALGORITHMS: dict[str, AlgorithmSpec] = {
    "traditional": AlgorithmSpec(
        "traditional", traditional.NAME, compute_traditional,
        traditional.TIME_COMPLEXITY, traditional.SPACE_COMPLEXITY, "#8B7FE0",
    ),
    "standard": AlgorithmSpec(
        "standard", standard_sieve.NAME, compute_standard_sieve,
        standard_sieve.TIME_COMPLEXITY, standard_sieve.SPACE_COMPLEXITY, "#0E9F8E",
    ),
    "linear": AlgorithmSpec(
        "linear", linear_sieve.NAME, compute_linear_sieve,
        linear_sieve.TIME_COMPLEXITY, linear_sieve.SPACE_COMPLEXITY, "#2F5EA8",
    ),
}

ALGORITHM_BY_NAME: dict[str, AlgorithmSpec] = {spec.name: spec for spec in ALGORITHMS.values()}

__all__ = [
    "ALGORITHMS", "ALGORITHM_BY_NAME", "AlgorithmSpec", "ALL_FUNCTIONS", "FUNCTION_LABELS",
    "FUNCTION_SYMBOLS", "PRIME", "PHI", "TAU", "SIGMA", "ArithmeticResult", "results_identical",
    "compute_traditional", "compute_standard_sieve", "compute_linear_sieve",
]
