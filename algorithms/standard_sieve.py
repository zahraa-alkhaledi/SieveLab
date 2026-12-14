"""
Algorithm 2 — Optimised standard sieve (modified Sieve of Eratosthenes).

Prime detection
    The classical sieve: for every p with p*p <= N that is still unmarked,
    mark p*p, p*p+p, ... as composite.

Multiplicative functions (prime-factor and prime-power updates)
    Every remaining unmarked p is prime, and it is the *only* place where the
    contribution of p to phi, tau and sigma is applied:

    * phi   : for every multiple m of p:          phi[m] -= phi[m] // p
              (starting from phi[m] = m this multiplies by (1 - 1/p) exactly once
              per distinct prime divisor, giving phi(m) = m * prod(1 - 1/p)).
    * tau   : for every prime power q = p^k <= N and every multiple m of q:
                  tau[m] = tau[m] // k * (k + 1)
              After the k-th pass the factor contributed by p is (k+1); the
              division is exact because tau[m] currently contains the factor k
              (set by the previous pass, or 1 when k = 1).
    * sigma : the same scheme with the geometric sums S_k = 1 + p + ... + p^k:
                  sigma[m] = sigma[m] // S_{k-1} * S_k     (S_0 = 1).

Complexity
    Every prime p touches N/p + N/p^2 + ... <= N/(p-1) cells, so the total work is
        sum_{p <= N} N/(p-1) = N * (ln ln N + O(1))      (Mertens' second theorem),
    i.e. **O(N log log N)** time and O(N) space.  The pure prime-only sieve is
    likewise O(N log log N), because it starts each prime at p*p.
"""

from __future__ import annotations

from array import array

from .arithmetic_functions import (
    PHI,
    SIGMA,
    TAU,
    ArithmeticResult,
    new_int_array,
    normalize_functions,
)

NAME = "Standard Sieve"
SHORT_NAME = "Standard Sieve"
TIME_COMPLEXITY = "O(N log log N)"
SPACE_COMPLEXITY = "O(N)"


def compute_standard_sieve(n_max: int, functions=None) -> ArithmeticResult:
    """Compute the requested functions for 1..n_max with a modified Eratosthenes sieve."""
    if n_max < 1:
        raise ValueError("n_max must be a positive integer")
    requested = normalize_functions(functions)
    want_phi, want_tau, want_sigma = PHI in requested, TAU in requested, SIGMA in requested
    need_multiplicative = want_phi or want_tau or want_sigma

    size = n_max + 1
    # composite[k] == 1 once k is known to be composite
    composite = bytearray(size)
    phi = array_range(size) if want_phi else None
    tau = new_int_array(size, 1) if want_tau else None
    sigma = new_int_array(size, 1) if want_sigma else None

    if not need_multiplicative:
        # Classical Sieve of Eratosthenes (prime flags only).
        p = 2
        while p * p <= n_max:
            if not composite[p]:
                for multiple in range(p * p, size, p):
                    composite[multiple] = 1
            p += 1
    else:
        for p in range(2, size):
            if composite[p]:
                continue
            # p is prime: eliminate its multiples (starting at p*p suffices)
            for multiple in range(p * p, size, p):
                composite[multiple] = 1

            if want_phi:
                for multiple in range(p, size, p):
                    phi[multiple] -= phi[multiple] // p

            if want_tau or want_sigma:
                prime_power = p          # q = p^k
                exponent = 1             # k
                previous_sum = 1         # S_{k-1}
                current_sum = 1 + p      # S_k
                while prime_power <= n_max:
                    if want_tau:
                        for multiple in range(prime_power, size, prime_power):
                            tau[multiple] = tau[multiple] // exponent * (exponent + 1)
                    if want_sigma:
                        for multiple in range(prime_power, size, prime_power):
                            sigma[multiple] = sigma[multiple] // previous_sum * current_sum
                    prime_power *= p
                    exponent += 1
                    previous_sum = current_sum
                    current_sum = current_sum * p + 1

    if tau is not None:
        tau[0] = 0  # index 0 is unused; keep it 0 like the other algorithms
    if sigma is not None:
        sigma[0] = 0
    is_prime = invert_flags(composite)
    return ArithmeticResult(n_max, NAME, requested, is_prime, phi, tau, sigma)


_INVERT_TABLE = bytes([1, 0]) + bytes(254)


def invert_flags(composite: bytearray) -> bytearray:
    """Turn composite flags into prime flags (0 <-> 1), with 0 and 1 not prime."""
    is_prime = composite.translate(_INVERT_TABLE)
    is_prime[0] = 0
    if len(is_prime) > 1:
        is_prime[1] = 0
    return is_prime


def array_range(size: int) -> array:
    """Return array('q') holding 0, 1, ..., size-1 (initial values phi[m] = m)."""
    return array("q", range(size))


# --------------------------------------------------------------------------- #
# Step-by-step trace for the educational visualisation (small N only)
# --------------------------------------------------------------------------- #
# Cell states used by the visualisation
STATE_UNPROCESSED = "unprocessed"
STATE_ONE = "one"
STATE_CURRENT = "current"
STATE_ELIMINATED = "eliminated"
STATE_NEW_ELIMINATED = "new_eliminated"
STATE_PRIME = "prime"


def eratosthenes_steps(n_max: int) -> list[dict]:
    """Return the Sieve of Eratosthenes on 2..n_max as a list of snapshots.

    Each snapshot holds the state of every cell 1..n_max, the current prime,
    the numbers eliminated in that step, and a plain-English explanation.
    """
    if n_max < 2:
        raise ValueError("n_max must be at least 2")
    states = [STATE_UNPROCESSED] * (n_max + 1)
    states[1] = STATE_ONE
    steps: list[dict] = [{
        "title": "Initial grid",
        "current": None,
        "eliminated": [],
        "states": states[1:],
        "explanation": (
            f"All numbers from 2 to {n_max} start unprocessed. The number 1 is neither prime "
            f"nor composite, so it is excluded from the sieve."
        ),
    }]
    p = 2
    while p * p <= n_max:
        if states[p] == STATE_UNPROCESSED:
            new = [m for m in range(p * p, n_max + 1, p) if states[m] != STATE_ELIMINATED]
            already = sum(1 for m in range(p * p, n_max + 1, p) if states[m] == STATE_ELIMINATED)
            # confirm primes below p that are still unprocessed
            for k in range(2, p):
                if states[k] == STATE_UNPROCESSED:
                    states[k] = STATE_PRIME
            snap = states[:]
            snap[p] = STATE_CURRENT
            for m in new:
                snap[m] = STATE_NEW_ELIMINATED
            start_phrase = "4" if p == 2 else f"{p * p} (= {p}²)"
            if p == 2:
                text = f"2 is a prime number. Eliminate its multiples starting from 4."
            else:
                text = (
                    f"{p} is a prime number (no smaller prime divides it). Eliminate its unmarked "
                    f"multiples starting from {start_phrase}; smaller multiples were already removed "
                    f"by smaller primes."
                )
            text += f" {len(new)} number(s) eliminated"
            text += f", {already} were already eliminated." if already else "."
            steps.append({
                "title": f"Prime {p}",
                "current": p,
                "eliminated": new,
                "states": snap[1:],
                "explanation": text,
            })
            states[p] = STATE_PRIME
            for m in new:
                states[m] = STATE_ELIMINATED
        p += 1
    for k in range(2, n_max + 1):
        if states[k] == STATE_UNPROCESSED:
            states[k] = STATE_PRIME
    count = sum(1 for s in states if s == STATE_PRIME)
    steps.append({
        "title": "Sieve complete",
        "current": None,
        "eliminated": [],
        "states": states[1:],
        "explanation": (
            f"The next candidate p satisfies p² > {n_max}, so every number still unmarked is prime: "
            f"any composite ≤ {n_max} has a prime factor ≤ √{n_max} ≈ {n_max ** 0.5:.2f} and was "
            f"already eliminated. Result: π({n_max}) = {count} primes."
        ),
    })
    return steps
