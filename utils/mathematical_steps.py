"""
Dynamic generation of step-by-step LaTeX derivations for a single integer.

Used by the Mathematical Explorer page.  Every expression is produced from the
actual factorisation of the user's input, so the explanation is always exact.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import gcd

from algorithms.arithmetic_functions import (
    divisors,
    factorize,
    phi_from_factors,
    sigma_from_factors,
    tau_from_factors,
)


@dataclass
class Derivation:
    n: int
    factors: list[tuple[int, int]]
    factorization: str
    divisors: list[int] | None
    phi_steps: list[str]
    tau_steps: list[str]
    sigma_steps: list[str]
    phi: int
    tau: int
    sigma: int
    classification: str


def _power(p: int, a: int) -> str:
    return f"{p}^{{{a}}}"


def factorization_latex(n: int, factors: list[tuple[int, int]]) -> str:
    if n == 1:
        return r"1 = \text{(empty product: 1 has no prime factors)}"
    return f"{n} = " + r" \times ".join(_power(p, a) for p, a in factors)


def derive(n: int, max_divisors: int = 5000) -> Derivation:
    """Build every intermediate expression for the integer ``n``."""
    factors = factorize(n)
    phi = phi_from_factors(n, factors)
    tau = tau_from_factors(factors)
    sigma = sigma_from_factors(factors)
    classification = "neither prime nor composite" if n == 1 else (
        "prime" if len(factors) == 1 and factors[0][1] == 1 else "composite")

    # --- phi ---------------------------------------------------------------
    if n == 1:
        phi_steps = [r"\varphi(1) = 1 \quad \text{(by definition: } \gcd(1,1)=1\text{)}"]
    else:
        product = r" \times ".join(rf"\left(1 - \frac{{1}}{{{p}}}\right)" for p, _ in factors)
        fractions = r" \times ".join(rf"\frac{{{p - 1}}}{{{p}}}" for p, _ in factors)
        numerator = 1
        denominator = 1
        for p, _ in factors:
            numerator *= p - 1
            denominator *= p
        phi_steps = [
            rf"\varphi(n) = n \prod_{{p \mid n}} \left(1 - \frac{{1}}{{p}}\right)",
            rf"\varphi({n}) = {n} \times {product}",
            rf"\varphi({n}) = {n} \times {fractions} = {n} \times \frac{{{numerator}}}{{{denominator}}}",
            rf"\varphi({n}) = {phi}",
        ]

    # --- tau ---------------------------------------------------------------
    if n == 1:
        tau_steps = [r"\tau(1) = 1 \quad \text{(the only divisor of 1 is 1)}"]
    else:
        exps = "".join(f"({a} + 1)" for _, a in factors)
        vals = r" \times ".join(str(a + 1) for _, a in factors)
        tau_steps = [
            r"\tau(n) = \prod_{i=1}^{k} (a_i + 1)",
            rf"\tau({n}) = {exps}",
            rf"\tau({n}) = {vals} = {tau}" if len(factors) > 1 else rf"\tau({n}) = {tau}",
        ]

    # --- sigma -------------------------------------------------------------
    if n == 1:
        sigma_steps = [r"\sigma(1) = 1"]
    else:
        geometric = []
        closed = []
        values = []
        for p, a in factors:
            terms = [str(p**k) for k in range(a + 1)] if a <= 6 else [
                "1", str(p), r"\cdots", str(p**a)]
            geometric.append("(" + " + ".join(terms) + ")")
            closed.append(rf"\frac{{{p}^{{{a + 1}}} - 1}}{{{p} - 1}}")
            values.append(str((p ** (a + 1) - 1) // (p - 1)))
        sigma_steps = [
            r"\sigma(n) = \prod_{i=1}^{k} \frac{p_i^{\,a_i+1} - 1}{p_i - 1}",
            rf"\sigma({n}) = " + r" \times ".join(closed),
            rf"\sigma({n}) = " + "".join(geometric),
            rf"\sigma({n}) = " + r" \times ".join(values) + f" = {sigma}"
            if len(values) > 1 else rf"\sigma({n}) = {sigma}",
        ]

    divs = divisors(n) if tau <= max_divisors else None
    return Derivation(n, factors, factorization_latex(n, factors), divs, phi_steps, tau_steps,
                      sigma_steps, phi, tau, sigma, classification)


def coprimes(n: int, limit: int = 2000) -> list[int] | None:
    """Integers 1 <= k <= n with gcd(k, n) = 1, or None when n exceeds ``limit``."""
    if n > limit:
        return None
    return [k for k in range(1, n + 1) if gcd(k, n) == 1]


def factor_tree_dot(n: int, max_nodes: int = 60) -> str | None:
    """Graphviz DOT for a factor tree that repeatedly splits off the smallest prime."""
    if n < 4:
        return None
    lines = [
        "digraph G {",
        'graph [bgcolor="transparent", nodesep=0.35, ranksep=0.4];',
        'node [shape=circle, style="filled", fontname="Segoe UI", fontsize=12, penwidth=1.2, '
        'width=0.55, fixedsize=false];',
        'edge [color="#94A3B8", arrowhead=none];',
    ]
    node_id = 0
    remaining = n
    current = f"n{node_id}"
    lines.append(f'{current} [label="{n}", fillcolor="#E7ECF4", color="#0B2545", fontcolor="#0B2545"];')
    count = 1
    for p, a in factorize(n):
        for _ in range(a):
            if remaining == p:
                lines.append(f'{current} [fillcolor="#0E9F8E", color="#0B8577", fontcolor="white"];')
                break
            node_id += 1
            prime_node = f"n{node_id}"
            node_id += 1
            rest_node = f"n{node_id}"
            remaining //= p
            lines.append(f'{prime_node} [label="{p}", fillcolor="#0E9F8E", color="#0B8577", fontcolor="white"];')
            lines.append(f'{rest_node} [label="{remaining}", fillcolor="#E7ECF4", color="#0B2545", fontcolor="#0B2545"];')
            lines.append(f"{current} -> {prime_node}; {current} -> {rest_node};")
            current = rest_node
            count += 2
            if count > max_nodes:
                return None
    lines.append("}")
    return "\n".join(lines)


def multiplicative_latex(symbol: str, a: int, b: int, fa: int, fb: int, fab: int) -> list[str]:
    """LaTeX lines comparing f(ab) with f(a) f(b)."""
    equal = fab == fa * fb
    relation = "=" if equal else r"\neq"
    return [
        rf"{symbol}({a} \times {b}) = {symbol}({a * b}) = {fab}",
        rf"{symbol}({a}) \times {symbol}({b}) = {fa} \times {fb} = {fa * fb}",
        rf"{symbol}({a * b}) \; {relation} \; {symbol}({a})\,{symbol}({b})",
    ]
