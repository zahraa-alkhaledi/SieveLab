"""Page 5 — Mathematical Explorer: step-by-step derivations for one integer."""

from __future__ import annotations

from math import gcd

import streamlit as st

from algorithms import PHI, SIGMA, TAU
from algorithms.arithmetic_functions import SINGLE_FUNCTIONS, factorize
from components.layout import callout, footer, page_header, section_title
from components.metrics import metric_row
from utils.mathematical_steps import coprimes, derive, factor_tree_dot, multiplicative_latex
from utils.validation import MAX_EXPLORER_N, parse_positive_int

SYMBOLS = {PHI: r"\varphi", TAU: r"\tau", SIGMA: r"\sigma"}
NAMES = {PHI: "Euler's totient φ", TAU: "Number of divisors τ", SIGMA: "Sum of divisors σ"}


def _step(number: int, title: str) -> None:
    st.markdown(f'<div class="step-head"><div class="num">{number}</div><div class="title">{title}</div></div>',
                unsafe_allow_html=True)


def _chips(values: list[int], tone: str = "", limit: int = 400) -> str:
    shown = values[:limit]
    html = "".join(f'<span class="chip {tone}">{v:,}</span>' for v in shown)
    if len(values) > limit:
        html += f'<span class="chip">… {len(values) - limit:,} more</span>'
    return html


def render() -> None:
    page_header("Learning", "Mathematical Explorer",
                "Enter any integer and follow the complete derivation of its prime factorisation, divisors, "
                "φ(n), τ(n) and σ(n). Every formula below is generated from your input.")

    st.session_state.setdefault("explorer_n", "12")
    c1, c2 = st.columns([1, 3])
    text = c1.text_input("Integer n", key="explorer_n",
                         help=f"1 ≤ n ≤ {MAX_EXPLORER_N:,} (factorised by trial division).")
    with c2:
        st.markdown("<div style='height:1.75rem'></div>", unsafe_allow_html=True)
        examples = st.columns(7)
        for col, value in zip(examples, [12, 36, 97, 100, 360, 1024, 9999]):
            col.button(f"{value:,}", key=f"example_{value}", width="stretch",
                       on_click=lambda v=value: st.session_state.update(explorer_n=str(v)))
    n, error = parse_positive_int(text, 1, MAX_EXPLORER_N)
    if error:
        st.error(error, icon=":material/error:")
        multiplicative_lab()
        footer()
        return

    d = derive(n)
    metric_row([
        ("n", f"{n:,}", d.classification, "navy"),
        ("φ(n)", f"{d.phi:,}", "integers ≤ n coprime to n", "teal"),
        ("τ(n)", f"{d.tau:,}", "number of divisors", "purple"),
        ("σ(n)", f"{d.sigma:,}", "sum of divisors", "navy"),
    ])

    _step(1, "Prime factorisation")
    st.latex(d.factorization)
    if n == 1:
        st.markdown("1 is **neither prime nor composite**; it is the empty product of primes.")
    elif d.classification == "prime":
        st.markdown(f"{n:,} has no divisor between 2 and ⌊√{n}⌋ = {int(n ** 0.5):,}, so it is **prime**.")
    tree = factor_tree_dot(n)
    if tree:
        with st.expander("Factor tree (split off the smallest prime at each level)", expanded=True,
                         icon=":material/account_tree:"):
            st.graphviz_chart(tree, width="content")

    _step(2, "List of divisors")
    if d.divisors is None:
        st.markdown(f"n has τ(n) = {d.tau:,} divisors; too many to list.")
    else:
        st.markdown(
            "Every divisor has the form $\\prod p_i^{b_i}$ with $0 \\le b_i \\le a_i$, which is why there are "
            "$\\prod (a_i + 1)$ of them.")
        st.markdown(_chips(d.divisors, "teal"), unsafe_allow_html=True)
        if len(d.divisors) <= 30:
            st.latex(r"\{" + ", ".join(str(x) for x in d.divisors) + r"\}" +
                     rf"\quad \Rightarrow \quad \sum = {sum(d.divisors)}")

    _step(3, "Euler's totient calculation")
    for line in d.phi_steps:
        st.latex(line)
    cop = coprimes(n)
    if cop is not None:
        st.markdown(f"**Check by enumeration** — the {len(cop):,} integers $1 \\le k \\le {n}$ with "
                    f"$\\gcd(k, {n}) = 1$:")
        st.markdown(_chips(cop, "purple"), unsafe_allow_html=True)
    else:
        st.caption("Coprime integers are listed for n ≤ 2,000.")

    _step(4, "Number of divisors")
    for line in d.tau_steps:
        st.latex(line)

    _step(5, "Sum of divisors")
    for line in d.sigma_steps:
        st.latex(line)
    if n > 1:
        perfect = "perfect" if d.sigma == 2 * n else ("abundant" if d.sigma > 2 * n else "deficient")
        st.caption(f"σ(n) − n = {d.sigma - n:,}, so {n:,} is a **{perfect}** number "
                   f"(σ(n) {'=' if perfect == 'perfect' else ('>' if perfect == 'abundant' else '<')} 2n).")

    _step(6, "Final results")
    st.latex(rf"\varphi({n}) = {d.phi}, \qquad \tau({n}) = {d.tau}, \qquad \sigma({n}) = {d.sigma}")

    multiplicative_lab()
    footer()


def multiplicative_lab() -> None:
    section_title("Multiplicative property lab")
    st.markdown("A function $f$ is multiplicative when $f(ab) = f(a)f(b)$ **for every coprime pair** $a, b$. "
                "Enter two integers and test the identity for φ, τ and σ.")
    c1, c2, c3 = st.columns([1, 1, 2])
    a_text = c1.text_input("a", value="4")
    b_text = c2.text_input("b", value="9")
    a, error_a = parse_positive_int(a_text, 1, 10**7)
    b, error_b = parse_positive_int(b_text, 1, 10**7)
    if error_a or error_b:
        st.error(f"a: {error_a}" if error_a else f"b: {error_b}", icon=":material/error:")
        return
    g = gcd(a, b)
    with c3:
        st.markdown("<div style='height:1.8rem'></div>", unsafe_allow_html=True)
        if g == 1:
            st.success(f"gcd({a}, {b}) = 1 — the numbers are coprime, so the identity is guaranteed.",
                       icon=":material/check_circle:")
        else:
            st.warning(f"gcd({a}, {b}) = {g} — not coprime, so the identity is **not guaranteed**.",
                       icon=":material/warning:")

    cols = st.columns(3)
    for col, key in zip(cols, (PHI, TAU, SIGMA)):
        f = SINGLE_FUNCTIONS[key]
        fa, fb, fab = f(a), f(b), f(a * b)
        with col, st.container(border=True):
            st.markdown(f"**{NAMES[key]}**")
            for line in multiplicative_latex(SYMBOLS[key], a, b, fa, fb, fab):
                st.latex(line)
            if fab == fa * fb:
                st.markdown(":green[**Holds**]" + ("" if g == 1 else " (by coincidence, not by the theorem)"))
            else:
                st.markdown(":red[**Fails**] — expected, because a and b share a prime factor.")

    if g != 1:
        shared = [p for p, _ in factorize(g)]
        callout(
            f"<b>Why can it fail?</b> a and b share the prime(s) {', '.join(map(str, shared))}. The proof of "
            "multiplicativity splits every divisor d of ab uniquely as d = d₁d₂ with d₁ | a and d₂ | b; that "
            "bijection exists only when gcd(a, b) = 1. With shared primes, exponents add (e.g. 2¹·2¹ = 2²), "
            "and τ(2²) = 3 ≠ τ(2)·τ(2) = 4. Functions with f(ab) = f(a)f(b) for <i>all</i> a, b are called "
            "<i>completely multiplicative</i>; φ, τ and σ are not.", "purple")
