"""
Automated correctness tests for SieveLab.

The independent reference implementation used here is deliberately naive and
shares no code with the three algorithms under test:

* divisors are enumerated by checking every d in 1..n,
* phi(n) is computed by counting k in 1..n with gcd(k, n) == 1,
* primality is "exactly two divisors".
"""

from __future__ import annotations

from math import gcd

import pytest

from algorithms import (
    ALGORITHMS,
    PHI,
    PRIME,
    SIGMA,
    TAU,
    compute_linear_sieve,
    compute_standard_sieve,
    compute_traditional,
    results_identical,
)
from algorithms.arithmetic_functions import (
    check_multiplicative,
    divisors,
    factorize,
    normalize_functions,
)
from algorithms.linear_sieve import linear_sieve_trace
from algorithms.standard_sieve import eratosthenes_steps
from utils.validation import parse_positive_int, parse_size_list

ALL_IMPLEMENTATIONS = [compute_traditional, compute_standard_sieve, compute_linear_sieve]
IMPLEMENTATION_IDS = ["traditional", "standard", "linear"]


# --------------------------------------------------------------------------- #
# Independent brute-force reference
# --------------------------------------------------------------------------- #
def ref_divisors(n: int) -> list[int]:
    return [d for d in range(1, n + 1) if n % d == 0]


def ref_phi(n: int) -> int:
    return sum(1 for k in range(1, n + 1) if gcd(k, n) == 1)


def ref_tau(n: int) -> int:
    return len(ref_divisors(n))


def ref_sigma(n: int) -> int:
    return sum(ref_divisors(n))


def ref_is_prime(n: int) -> bool:
    return ref_tau(n) == 2


# --------------------------------------------------------------------------- #
# Expected values from the specification
# --------------------------------------------------------------------------- #
KNOWN_VALUES = [
    # n, phi, tau, sigma
    (1, 1, 1, 1),
    (2, 1, 2, 3),
    (6, 2, 4, 12),
    (12, 4, 6, 28),
    (36, 12, 9, 91),
    (100, 40, 9, 217),
]

PRIME_COUNTS = [(10, 4), (100, 25), (1_000, 168), (10_000, 1_229), (100_000, 9_592)]


@pytest.fixture(scope="module", params=list(zip(ALL_IMPLEMENTATIONS, IMPLEMENTATION_IDS)), ids=IMPLEMENTATION_IDS)
def result_up_to_200(request):
    algorithm, _ = request.param
    return algorithm(200)


@pytest.mark.parametrize("n, phi, tau, sigma", KNOWN_VALUES)
def test_known_values(result_up_to_200, n, phi, tau, sigma):
    assert result_up_to_200.phi[n] == phi
    assert result_up_to_200.tau[n] == tau
    assert result_up_to_200.sigma[n] == sigma


def test_one_is_neither_prime_nor_composite(result_up_to_200):
    assert result_up_to_200.is_prime[1] == 0
    assert result_up_to_200.classify(1) == "Neither"
    assert result_up_to_200.classify(2) == "Prime"
    assert result_up_to_200.classify(4) == "Composite"


def test_against_independent_reference(result_up_to_200):
    for n in range(1, 201):
        assert result_up_to_200.phi[n] == ref_phi(n), f"phi({n})"
        assert result_up_to_200.tau[n] == ref_tau(n), f"tau({n})"
        assert result_up_to_200.sigma[n] == ref_sigma(n), f"sigma({n})"
        assert bool(result_up_to_200.is_prime[n]) == ref_is_prime(n), f"prime({n})"


@pytest.mark.parametrize("algorithm", ALL_IMPLEMENTATIONS, ids=IMPLEMENTATION_IDS)
@pytest.mark.parametrize("n_max, expected", PRIME_COUNTS)
def test_prime_counts(algorithm, n_max, expected):
    if algorithm is compute_traditional and n_max > 10_000:
        pytest.skip("baseline is covered up to 10^4 here; large sizes in test_large_prime_counts")
    assert algorithm(n_max, [PRIME]).prime_count == expected


@pytest.mark.parametrize("algorithm", [compute_standard_sieve, compute_linear_sieve], ids=["standard", "linear"])
def test_prime_count_one_million(algorithm):
    assert algorithm(1_000_000, [PRIME]).prime_count == 78_498


def test_large_prime_counts_traditional():
    assert compute_traditional(100_000, [PRIME]).prime_count == 9_592


@pytest.mark.parametrize("prime", [2, 3, 5, 7, 97, 101, 997, 7919])
def test_prime_values(prime):
    for algorithm in ALL_IMPLEMENTATIONS:
        result = algorithm(prime)
        assert result.is_prime[prime] == 1
        assert result.phi[prime] == prime - 1
        assert result.tau[prime] == 2
        assert result.sigma[prime] == prime + 1


@pytest.mark.parametrize("p, k", [(2, 1), (2, 5), (2, 10), (3, 4), (5, 3), (7, 3), (11, 2), (31, 2)])
def test_prime_powers(p, k):
    n = p**k
    for algorithm in ALL_IMPLEMENTATIONS:
        result = algorithm(n)
        assert result.phi[n] == p**k - p ** (k - 1)
        assert result.tau[n] == k + 1
        assert result.sigma[n] == (p ** (k + 1) - 1) // (p - 1)


@pytest.mark.parametrize("square", [4, 9, 16, 25, 36, 49, 64, 81, 100, 144, 3600])
def test_perfect_squares_have_odd_tau(square):
    for algorithm in ALL_IMPLEMENTATIONS:
        tau = algorithm(square, [TAU]).tau
        assert tau[square] % 2 == 1
        assert tau[square] == ref_tau(square)


@pytest.mark.parametrize("composite", [4, 6, 8, 9, 10, 15, 21, 30, 210, 2310, 9999])
def test_composites(composite):
    for algorithm in ALL_IMPLEMENTATIONS:
        result = algorithm(composite)
        assert result.is_prime[composite] == 0
        assert result.phi[composite] == ref_phi(composite)
        assert result.sigma[composite] == ref_sigma(composite)


@pytest.mark.parametrize("a, b", [(3, 4), (5, 7), (8, 9), (12, 35), (16, 25), (1, 17), (27, 64)])
@pytest.mark.parametrize("function", [PHI, TAU, SIGMA])
def test_multiplicative_property_coprime(a, b, function):
    outcome = check_multiplicative(a, b, function)
    assert outcome["coprime"]
    assert outcome["equal"]


@pytest.mark.parametrize("a, b, function", [(2, 2, PHI), (2, 4, TAU), (6, 4, SIGMA), (12, 18, PHI)])
def test_multiplicative_property_can_fail_when_not_coprime(a, b, function):
    outcome = check_multiplicative(a, b, function)
    assert not outcome["coprime"]
    assert not outcome["equal"]


def test_all_three_algorithms_agree_large():
    n = 50_000
    reference = compute_linear_sieve(n)
    for algorithm in (compute_standard_sieve, compute_traditional):
        identical, messages = results_identical(reference, algorithm(n))
        assert identical, messages


def test_sieves_agree_one_million():
    identical, messages = results_identical(compute_linear_sieve(1_000_000), compute_standard_sieve(1_000_000))
    assert identical, messages


@pytest.mark.parametrize("subset", [[PRIME], [PHI], [TAU], [SIGMA], [PHI, SIGMA], [TAU, SIGMA]])
def test_function_subsets(subset):
    for algorithm in ALL_IMPLEMENTATIONS:
        result = algorithm(500, subset)
        full = compute_linear_sieve(500)
        assert result.is_prime == full.is_prime
        for name in (PHI, TAU, SIGMA):
            values = getattr(result, name)
            if name in subset:
                assert values == getattr(full, name)
            else:
                assert values is None


@pytest.mark.parametrize("algorithm", ALL_IMPLEMENTATIONS, ids=IMPLEMENTATION_IDS)
def test_boundary_n_equals_one_and_two(algorithm):
    one = algorithm(1)
    assert one.prime_count == 0 and one.phi[1] == 1 and one.tau[1] == 1 and one.sigma[1] == 1
    two = algorithm(2)
    assert two.prime_count == 1 and two.is_prime[2] == 1 and two.sigma[2] == 3


@pytest.mark.parametrize("algorithm", ALL_IMPLEMENTATIONS, ids=IMPLEMENTATION_IDS)
@pytest.mark.parametrize("bad", [0, -5])
def test_invalid_n_rejected(algorithm, bad):
    with pytest.raises(ValueError):
        algorithm(bad)


def test_unknown_function_rejected():
    with pytest.raises(ValueError):
        normalize_functions(["phi", "mobius"])


def test_registry_complete():
    assert set(ALGORITHMS) == {"traditional", "standard", "linear"}


# --------------------------------------------------------------------------- #
# Helpers, traces and validation
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("n", [1, 2, 12, 360, 997, 1024, 123456, 999983 * 2])
def test_factorize_and_divisors(n):
    product = 1
    for p, a in factorize(n):
        assert ref_is_prime(p) if p < 5000 else True
        product *= p**a
    assert product == n
    if n <= 5000:
        assert divisors(n) == ref_divisors(n)


def test_linear_trace_generates_each_composite_once():
    n = 150
    steps = linear_sieve_trace(n)
    composites = [s["m"] for s in steps if s["kind"] == "composite"]
    primes = [s["m"] for s in steps if s["kind"] == "prime"]
    assert len(composites) == len(set(composites))
    assert sorted(composites + primes) == list(range(2, n + 1))
    result = compute_linear_sieve(n)
    for s in steps:
        assert s["phi"] == result.phi[s["m"]]
        assert s["sigma"] == result.sigma[s["m"]]


def test_eratosthenes_steps_final_state():
    steps = eratosthenes_steps(100)
    final = steps[-1]["states"]
    assert sum(1 for s in final if s == "prime") == 25
    assert final[0] == "one"
    assert [s["current"] for s in steps[1:-1]] == [2, 3, 5, 7]


@pytest.mark.parametrize("text, expected", [("100", 100), (" 1,000 ", 1000), ("1_000_000", 1_000_000), ("1e6", 1_000_000)])
def test_parse_positive_int_valid(text, expected):
    value, error = parse_positive_int(text, minimum=1, maximum=10_000_000)
    assert error is None and value == expected


@pytest.mark.parametrize("text", ["", "abc", "-4", "0", "3.5", "99999999999"])
def test_parse_positive_int_invalid(text):
    value, error = parse_positive_int(text, minimum=1, maximum=10_000_000)
    assert value is None and error


def test_parse_size_list():
    sizes, errors = parse_size_list("100, 1000; 5e3 50 x", maximum=1_000_000)
    assert sizes == [50, 100, 1000, 5000]
    assert errors
