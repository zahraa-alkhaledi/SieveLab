"""
Algorithm 1 — Traditional baseline (independent trial-division factorisation).

Every integer n in 1..N is processed in isolation:

1. factorise n by trial division (divide by 2, then by odd d while d*d <= m);
2. derive the prime status and the requested functions from that factorisation
   using the closed-form formulas

       phi(n)   = n * prod(1 - 1/p)
       tau(n)   = prod(a_i + 1)
       sigma(n) = prod((p^(a_i+1) - 1) / (p - 1)).

No information is shared between different integers, which is exactly the
redundancy that sieve methods eliminate.  For fairness the factorisation of
each n is computed *once* and reused for all requested functions of that same
n (computing it once per function would only make the baseline slower).

Complexity:
    time  O(N * sqrt(N)) in the worst case (dominated by the primes, for which
          trial division runs all the way to sqrt(n)); the bound is tight up to
          a logarithmic factor because about N/ln N of the integers are prime.
    space O(N) for the output arrays, O(log n) auxiliary per integer.
"""

from __future__ import annotations

from .arithmetic_functions import (
    PHI,
    SIGMA,
    TAU,
    ArithmeticResult,
    is_prime_trial,
    new_int_array,
    normalize_functions,
)

NAME = "Traditional Algorithm"
SHORT_NAME = "Traditional"
TIME_COMPLEXITY = "O(N√N)"
SPACE_COMPLEXITY = "O(N)"


def compute_traditional(n_max: int, functions=None) -> ArithmeticResult:
    """Compute the requested arithmetic functions for 1..n_max by trial division.

    Args:
        n_max: upper bound N (N >= 1).
        functions: iterable of identifiers from
            :data:`algorithms.arithmetic_functions.ALL_FUNCTIONS`; ``None`` means all.

    Returns:
        An :class:`ArithmeticResult` with arrays of length N+1.
    """
    if n_max < 1:
        raise ValueError("n_max must be a positive integer")
    requested = normalize_functions(functions)
    want_phi, want_tau, want_sigma = PHI in requested, TAU in requested, SIGMA in requested
    need_factorization = want_phi or want_tau or want_sigma

    size = n_max + 1
    is_prime = bytearray(size)
    phi = new_int_array(size) if want_phi else None
    tau = new_int_array(size) if want_tau else None
    sigma = new_int_array(size) if want_sigma else None

    if not need_factorization:
        # Only primality requested: an independent trial-division test per n.
        for n in range(2, size):
            if is_prime_trial(n):
                is_prime[n] = 1
        return ArithmeticResult(n_max, NAME, requested, is_prime)

    for n in range(1, size):
        # ---- independent trial-division factorisation of n ---------------
        remaining = n
        phi_value = n
        tau_value = 1
        sigma_value = 1

        if remaining % 2 == 0:
            exponent = 0
            while remaining % 2 == 0:
                remaining //= 2
                exponent += 1
            phi_value -= phi_value // 2
            tau_value *= exponent + 1
            sigma_value *= (1 << (exponent + 1)) - 1          # (2^(a+1)-1)/(2-1)

        divisor = 3
        while divisor * divisor <= remaining:
            if remaining % divisor == 0:
                exponent = 0
                while remaining % divisor == 0:
                    remaining //= divisor
                    exponent += 1
                phi_value -= phi_value // divisor
                tau_value *= exponent + 1
                sigma_value *= (divisor ** (exponent + 1) - 1) // (divisor - 1)
            divisor += 2

        if remaining > 1:  # one prime factor > sqrt(original n) remains
            phi_value -= phi_value // remaining
            tau_value *= 2
            sigma_value *= remaining + 1
            if remaining == n:  # no divisor found at all -> n is an odd prime
                is_prime[n] = 1
        elif n == 2:  # the only even prime
            is_prime[n] = 1

        # ---- store requested values ----------------------------------------
        if want_phi:
            phi[n] = phi_value
        if want_tau:
            tau[n] = tau_value
        if want_sigma:
            sigma[n] = sigma_value

    return ArithmeticResult(n_max, NAME, requested, is_prime, phi, tau, sigma)
