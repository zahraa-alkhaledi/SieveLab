"""
Shared definitions for the SieveLab arithmetic-function framework.

This module contains:

* the identifiers of the supported arithmetic functions,
* the :class:`ArithmeticResult` container returned by every algorithm,
* single-integer helpers (trial-division factorisation and the closed-form
  formulas for phi, tau and sigma) that are used by the traditional baseline,
  the Mathematical Explorer and the multiplicative-property demonstration.

All arrays are indexed directly by the integer ``n`` (index 0 is unused), so
``result.phi[12]`` is phi(12).  Integer arrays are stored in compact
``array('q')`` containers (8 bytes per element) instead of Python lists to keep
memory usage predictable for large ``N``.
"""

from __future__ import annotations

from array import array
from dataclasses import dataclass, field
from math import gcd
from typing import Callable, Iterable, Sequence

# --------------------------------------------------------------------------- #
# Function identifiers
# --------------------------------------------------------------------------- #
PRIME = "prime"
PHI = "phi"
TAU = "tau"
SIGMA = "sigma"

ALL_FUNCTIONS: tuple[str, ...] = (PRIME, PHI, TAU, SIGMA)

FUNCTION_LABELS: dict[str, str] = {
    PRIME: "Prime detection",
    PHI: "Euler's totient φ(n)",
    TAU: "Number of divisors τ(n)",
    SIGMA: "Sum of divisors σ(n)",
}

FUNCTION_SYMBOLS: dict[str, str] = {
    PRIME: "Prime Status",
    PHI: "φ(n)",
    TAU: "τ(n)",
    SIGMA: "σ(n)",
}


def normalize_functions(functions: Iterable[str] | None) -> frozenset[str]:
    """Return a validated, immutable set of requested function identifiers.

    Prime detection is always included because every algorithm produces the
    prime flags as a by-product (and the prime count is always reported).

    Raises:
        ValueError: if an unknown identifier is supplied.
    """
    requested = set(ALL_FUNCTIONS if functions is None else functions)
    unknown = requested - set(ALL_FUNCTIONS)
    if unknown:
        raise ValueError(f"Unknown arithmetic function(s): {sorted(unknown)}")
    requested.add(PRIME)
    return frozenset(requested)


def new_int_array(size: int, fill: int = 0) -> array:
    """Allocate a compact signed 64-bit integer array of ``size`` elements."""
    return array("q", [fill]) * size


# --------------------------------------------------------------------------- #
# Result container
# --------------------------------------------------------------------------- #
@dataclass
class ArithmeticResult:
    """Output of one algorithm run over the range 1..n_max.

    Attributes:
        n_max: upper bound N of the computed range.
        algorithm: human-readable algorithm name.
        functions: the set of computed function identifiers.
        is_prime: ``bytearray`` of length N+1; ``is_prime[k] == 1`` iff k is prime.
        phi, tau, sigma: ``array('q')`` of length N+1, or ``None`` when the
            function was not requested.
    """

    n_max: int
    algorithm: str
    functions: frozenset[str]
    is_prime: bytearray
    phi: array | None = None
    tau: array | None = None
    sigma: array | None = None
    _prime_count: int | None = field(default=None, repr=False)

    @property
    def prime_count(self) -> int:
        """pi(N): the number of primes <= N."""
        if self._prime_count is None:
            self._prime_count = self.is_prime.count(1)
        return self._prime_count

    def primes(self) -> list[int]:
        """Return the list of primes <= N (in increasing order)."""
        flags = self.is_prime
        return [k for k in range(2, self.n_max + 1) if flags[k]]

    def classify(self, n: int) -> str:
        """Return 'Prime', 'Composite' or 'Neither' (for n = 1)."""
        if n == 1:
            return "Neither"
        return "Prime" if self.is_prime[n] else "Composite"

    def values_for(self, n: int) -> dict[str, int | str | None]:
        """Return all computed values for a single integer ``n``."""
        return {
            "n": n,
            PRIME: self.classify(n),
            PHI: None if self.phi is None else self.phi[n],
            TAU: None if self.tau is None else self.tau[n],
            SIGMA: None if self.sigma is None else self.sigma[n],
        }


def results_identical(first: ArithmeticResult, second: ArithmeticResult) -> tuple[bool, list[str]]:
    """Compare two results element by element.

    Returns:
        ``(identical, messages)`` where ``messages`` describes every mismatch
        (at most one message per function, reporting the first differing n).
    """
    messages: list[str] = []
    if first.n_max != second.n_max:
        return False, [f"Different ranges: N={first.n_max} vs N={second.n_max}"]
    if first.is_prime != second.is_prime:
        k = next(i for i in range(first.n_max + 1) if first.is_prime[i] != second.is_prime[i])
        messages.append(f"Prime flags differ first at n={k}")
    for name in (PHI, TAU, SIGMA):
        a, b = getattr(first, name), getattr(second, name)
        if a is None or b is None:
            continue
        if a[1:] != b[1:]:  # index 0 is unused
            k = next(i for i in range(1, first.n_max + 1) if a[i] != b[i])
            messages.append(f"{FUNCTION_SYMBOLS[name]} differs first at n={k}: {a[k]} vs {b[k]}")
    return not messages, messages


# --------------------------------------------------------------------------- #
# Single-integer helpers (trial division)
# --------------------------------------------------------------------------- #
def factorize(n: int) -> list[tuple[int, int]]:
    """Prime factorisation of ``n`` by trial division.

    Returns a list of ``(prime, exponent)`` pairs in increasing prime order.
    ``factorize(1)`` returns ``[]`` (the empty product).

    Complexity: O(sqrt(n)) divisions in the worst case (n prime).
    """
    if n < 1:
        raise ValueError("factorize() requires a positive integer")
    factors: list[tuple[int, int]] = []
    remaining = n
    if remaining % 2 == 0:
        exponent = 0
        while remaining % 2 == 0:
            remaining //= 2
            exponent += 1
        factors.append((2, exponent))
    divisor = 3
    while divisor * divisor <= remaining:
        if remaining % divisor == 0:
            exponent = 0
            while remaining % divisor == 0:
                remaining //= divisor
                exponent += 1
            factors.append((divisor, exponent))
        divisor += 2
    if remaining > 1:
        factors.append((remaining, 1))
    return factors


def is_prime_trial(n: int) -> bool:
    """Deterministic primality test by trial division (1 is not prime)."""
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    divisor = 3
    while divisor * divisor <= n:
        if n % divisor == 0:
            return False
        divisor += 2
    return True


def phi_from_factors(n: int, factors: Sequence[tuple[int, int]]) -> int:
    """phi(n) = n * prod(1 - 1/p) computed exactly with integers."""
    result = n
    for prime, _ in factors:
        result -= result // prime
    return result


def tau_from_factors(factors: Sequence[tuple[int, int]]) -> int:
    """tau(n) = prod(a_i + 1)."""
    result = 1
    for _, exponent in factors:
        result *= exponent + 1
    return result


def sigma_from_factors(factors: Sequence[tuple[int, int]]) -> int:
    """sigma(n) = prod((p^(a+1) - 1) / (p - 1))."""
    result = 1
    for prime, exponent in factors:
        result *= (prime ** (exponent + 1) - 1) // (prime - 1)
    return result


def divisors(n: int) -> list[int]:
    """Sorted list of all positive divisors of ``n`` (built from its factorisation)."""
    divs = [1]
    for prime, exponent in factorize(n):
        divs = [d * prime**k for d in divs for k in range(exponent + 1)]
    return sorted(divs)


def phi_single(n: int) -> int:
    return phi_from_factors(n, factorize(n))


def tau_single(n: int) -> int:
    return tau_from_factors(factorize(n))


def sigma_single(n: int) -> int:
    return sigma_from_factors(factorize(n))


SINGLE_FUNCTIONS: dict[str, Callable[[int], int]] = {
    PHI: phi_single,
    TAU: tau_single,
    SIGMA: sigma_single,
}


def check_multiplicative(a: int, b: int, function: str) -> dict[str, int | bool]:
    """Evaluate f(a*b) and f(a)*f(b) for a multiplicative function ``f``.

    Returns a dictionary with the gcd, both sides and whether they are equal.
    The identity is *guaranteed* only when gcd(a, b) = 1.
    """
    func = SINGLE_FUNCTIONS[function]
    left = func(a * b)
    right = func(a) * func(b)
    return {
        "gcd": gcd(a, b),
        "coprime": gcd(a, b) == 1,
        "f_ab": left,
        "f_a": func(a),
        "f_b": func(b),
        "product": right,
        "equal": left == right,
    }
