"""
Algorithm 3 — Linear sieve (Euler's sieve) with unified multiplicative recurrences.

Core invariant
    Every composite m is written uniquely as m = i * p where p = spf(m) is the
    smallest prime factor of m and i = m / p.  Since spf(i) >= p, the composite
    m is produced exactly once: in the outer iteration for i, by the inner loop
    over primes p <= spf(i).  The inner loop *stops* as soon as p == spf(i)
    (or p * i > N), so no composite is ever generated twice, giving O(N) time.

Auxiliary arrays
    spf[n]      smallest prime factor of n
    exponent[n] exponent a of spf(n) in n           (needed for tau)
    geo_sum[n]  1 + p + p^2 + ... + p^a, p = spf(n)  (needed for sigma)

Recurrences for m = i * p   (p prime, p <= spf(i))

    Case 1: p < spf(i)  (p does not divide i, so gcd(i, p) = 1)
        phi(m)      = phi(i) * (p - 1)
        tau(m)      = tau(i) * 2
        sigma(m)    = sigma(i) * (1 + p)
        exponent[m] = 1,  geo_sum[m] = 1 + p

    Case 2: p == spf(i)  (p already divides i)
        phi(m)      = phi(i) * p
        exponent[m] = exponent[i] + 1
        tau(m)      = tau(i) / (exponent[i] + 1) * (exponent[m] + 1)
        geo_sum[m]  = geo_sum[i] * p + 1
        sigma(m)    = sigma(i) / geo_sum[i] * geo_sum[m]

    Primes p:  phi = p - 1, tau = 2, sigma = p + 1, exponent = 1, geo_sum = p + 1.

Complexity: O(N) time (each composite is written once, each i is visited once),
O(N) space (a constant number of arrays of length N+1 plus the prime list).
"""

from __future__ import annotations

from array import array
from typing import Any

from .arithmetic_functions import (
    PHI,
    SIGMA,
    TAU,
    ArithmeticResult,
    new_int_array,
    normalize_functions,
)

NAME = "Linear Sieve"
SHORT_NAME = "Linear Sieve"
TIME_COMPLEXITY = "O(N)"
SPACE_COMPLEXITY = "O(N)"


def compute_linear_sieve(n_max: int, functions=None) -> ArithmeticResult:
    """Compute the requested functions for 1..n_max with Euler's linear sieve."""
    if n_max < 1:
        raise ValueError("n_max must be a positive integer")
    requested = normalize_functions(functions)
    want_phi, want_tau, want_sigma = PHI in requested, TAU in requested, SIGMA in requested

    size = n_max + 1
    # smallest prime factor (0 = not yet known); 32-bit entries suffice for N < 2^31
    spf = array("i", [0]) * size
    is_prime = bytearray(size)
    primes: list[int] = []

    phi = new_int_array(size) if want_phi else None
    tau = new_int_array(size) if want_tau else None
    sigma = new_int_array(size) if want_sigma else None
    # exponent of spf(n) in n is at most log2(N) < 64, so one byte per entry suffices
    exponent = bytearray(size) if want_tau else None
    geo_sum = new_int_array(size) if want_sigma else None

    # n = 1 is the empty product: every multiplicative function equals 1.
    if want_phi:
        phi[1] = 1
    if want_tau:
        tau[1] = 1
    if want_sigma:
        sigma[1] = 1

    if not (want_phi or want_tau or want_sigma):
        # Pure linear prime sieve: only spf and the prime list are maintained.
        for i in range(2, size):
            if spf[i] == 0:
                spf[i] = i
                primes.append(i)
                is_prime[i] = 1
            spf_i = spf[i]
            limit = n_max // i
            for p in primes:
                if p > spf_i or p > limit:
                    break
                spf[i * p] = p
        return ArithmeticResult(n_max, NAME, requested, is_prime, _prime_count=len(primes))

    for i in range(2, size):
        if spf[i] == 0:                      # i is prime
            spf[i] = i
            primes.append(i)
            is_prime[i] = 1
            if want_phi:
                phi[i] = i - 1
            if want_tau:
                tau[i] = 2
                exponent[i] = 1
            if want_sigma:
                sigma[i] = i + 1
                geo_sum[i] = i + 1

        spf_i = spf[i]
        limit = n_max // i                   # p <= limit  <=>  i * p <= N
        for p in primes:
            if p > spf_i or p > limit:
                break
            m = i * p
            spf[m] = p
            if p == spf_i:                   # Case 2: p divides i
                if want_phi:
                    phi[m] = phi[i] * p
                if want_tau:
                    e_new = exponent[i] + 1
                    exponent[m] = e_new
                    tau[m] = tau[i] // e_new * (e_new + 1)
                if want_sigma:
                    g_new = geo_sum[i] * p + 1
                    geo_sum[m] = g_new
                    sigma[m] = sigma[i] // geo_sum[i] * g_new
                break                        # m's smallest prime factor is p; stop
            # Case 1: p < spf(i), gcd(i, p) = 1  -> multiplicativity
            if want_phi:
                phi[m] = phi[i] * (p - 1)
            if want_tau:
                exponent[m] = 1
                tau[m] = tau[i] * 2
            if want_sigma:
                geo_sum[m] = p + 1
                sigma[m] = sigma[i] * (p + 1)

    return ArithmeticResult(
        n_max, NAME, requested, is_prime, phi, tau, sigma, _prime_count=len(primes)
    )


# --------------------------------------------------------------------------- #
# Step-by-step trace for the educational visualisation (small N only)
# --------------------------------------------------------------------------- #
def linear_sieve_trace(n_max: int, max_steps: int = 5000) -> list[dict[str, Any]]:
    """Run the linear sieve on 1..n_max and record every elementary event.

    Each event is either the discovery of a prime (``kind == 'prime'``) or the
    generation of a composite ``m = i * p`` (``kind == 'composite'``).  The
    record contains the values that were *read* (from i) and *written* (for m),
    so that the visualisation can show which previously computed values were
    reused.  Intended for N <= a few hundred.
    """
    if n_max < 2:
        return []
    size = n_max + 1
    spf = [0] * size
    phi = [0] * size
    tau = [0] * size
    sigma = [0] * size
    exponent = [0] * size
    geo_sum = [0] * size
    phi[1] = tau[1] = sigma[1] = 1
    primes: list[int] = []
    steps: list[dict[str, Any]] = []

    for i in range(2, size):
        if spf[i] == 0:
            spf[i] = i
            primes.append(i)
            phi[i], tau[i], sigma[i] = i - 1, 2, i + 1
            exponent[i], geo_sum[i] = 1, i + 1
            steps.append({
                "kind": "prime", "i": i, "p": i, "m": i, "spf": i,
                "phi": phi[i], "tau": tau[i], "sigma": sigma[i],
                "case": "prime",
                "explanation": (
                    f"{i} was never generated as a product i·p, so it has no smaller prime "
                    f"factor: {i} is prime. φ({i}) = {i}-1 = {phi[i]}, τ({i}) = 2, "
                    f"σ({i}) = {i}+1 = {sigma[i]}."
                ),
                "primes_so_far": len(primes),
            })
        spf_i = spf[i]
        for p in primes:
            if p > spf_i or i * p > n_max:
                break
            m = i * p
            spf[m] = p
            if p == spf_i:
                phi[m] = phi[i] * p
                exponent[m] = exponent[i] + 1
                tau[m] = tau[i] // (exponent[i] + 1) * (exponent[m] + 1)
                geo_sum[m] = geo_sum[i] * p + 1
                sigma[m] = sigma[i] // geo_sum[i] * geo_sum[m]
                case = "p = spf(i)"
                explanation = (
                    f"{m} = {i} × {p}. Since {p} = spf({i}), {p} already divides {i} "
                    f"(exponent {exponent[i]} → {exponent[m]}). "
                    f"φ({m}) = φ({i})·{p} = {phi[i]}·{p} = {phi[m]}; "
                    f"τ({m}) = τ({i})/{exponent[i] + 1}·{exponent[m] + 1} = {tau[m]}; "
                    f"σ({m}) = σ({i})/{geo_sum[i]}·{geo_sum[m]} = {sigma[m]}. "
                    f"The inner loop now stops: any larger prime q would give i·q whose "
                    f"smallest prime factor is {p}, not q, so it will be generated later "
                    f"from a different i."
                )
            else:
                phi[m] = phi[i] * (p - 1)
                exponent[m] = 1
                tau[m] = tau[i] * 2
                geo_sum[m] = p + 1
                sigma[m] = sigma[i] * (p + 1)
                case = "p < spf(i)"
                explanation = (
                    f"{m} = {i} × {p}. Since {p} < spf({i}) = {spf_i}, gcd({i}, {p}) = 1 and "
                    f"multiplicativity applies: φ({m}) = φ({i})·({p}-1) = {phi[m]}; "
                    f"τ({m}) = τ({i})·2 = {tau[m]}; σ({m}) = σ({i})·({p}+1) = {sigma[m]}. "
                    f"{p} is the smallest prime factor of {m}, so this is the only time {m} "
                    f"is generated."
                )
            steps.append({
                "kind": "composite", "i": i, "p": p, "m": m, "spf": p,
                "phi": phi[m], "tau": tau[m], "sigma": sigma[m],
                "phi_i": phi[i], "tau_i": tau[i], "sigma_i": sigma[i],
                "case": case, "explanation": explanation,
                "primes_so_far": len(primes),
            })
            if len(steps) >= max_steps:
                return steps
            if p == spf_i:
                break
    return steps
