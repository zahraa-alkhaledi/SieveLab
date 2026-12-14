"""Page 1 — Home / Overview."""

from __future__ import annotations

import streamlit as st

from components.charts import plotly_config, theoretical_growth_chart
from components.layout import card, footer, go_to, html_table, section_title
from components.sieve_visualization import mini_sieve_grid_html


def render() -> None:
    st.markdown(
        """
<div class="hero">
  <span class="pill">MASTER'S RESEARCH PROJECT · COMPUTATIONAL NUMBER THEORY</span>
  <h1>High-Performance Sieve Framework for Multiplicative Arithmetic Functions</h1>
  <p>SieveLab computes prime numbers, Euler's totient φ(n), the number of divisors τ(n) and the sum of
  divisors σ(n) for every integer from 1 to N, and measures how sieve algorithms remove the redundant work
  of independent factorisation.</p>
  <div class="formula">f(a·b) = f(a)·f(b) whenever gcd(a, b) = 1</div>
</div>
""",
        unsafe_allow_html=True,
    )

    b1, b2, b3, _ = st.columns([1.2, 1.5, 1.3, 2.0])
    if b1.button("Start Computing", type="primary", icon=":material/play_arrow:", width="stretch"):
        go_to("computation")
    if b2.button("Explore Benchmarking", icon=":material/speed:", width="stretch"):
        go_to("benchmarking")
    if b3.button("Learn the Theory", icon=":material/menu_book:", width="stretch"):
        go_to("theory")

    section_title("Research context")
    c1, c2, c3 = st.columns(3)
    c1.markdown(card(
        "Research objective",
        "<p>Design, implement and evaluate a unified computational framework that evaluates several "
        "multiplicative arithmetic functions over the whole range 1..N, and quantify experimentally how "
        "sieve-based algorithms improve execution time, memory behaviour and scalability compared with a "
        "trial-division baseline.</p>", "◎", "navy"), unsafe_allow_html=True)
    c2.markdown(card(
        "Problem statement",
        "<p>Computing φ(n), τ(n) and σ(n) one integer at a time requires factorising every n "
        "independently. Factorisations of different integers share prime factors, yet the naive approach "
        "recomputes them, giving O(N√N) work. How much of this redundancy can sieve algorithms remove in "
        "practice, and does the asymptotically best algorithm also run fastest?</p>", "?", "teal"),
        unsafe_allow_html=True)
    c3.markdown(card(
        "What this platform provides",
        "<ul><li>Three independent implementations with identical outputs</li>"
        "<li>Live timing (perf_counter) and memory (tracemalloc) measurement</li>"
        "<li>Multi-size benchmarking with statistics</li>"
        "<li>Step-by-step mathematics and sieve animations</li></ul>", "▦", "purple"),
        unsafe_allow_html=True)

    section_title("Multiplicative arithmetic functions")
    st.markdown(
        "An arithmetic function $f:\\mathbb{N}\\to\\mathbb{C}$ is **multiplicative** if $f(1)=1$ and "
        "$f(ab)=f(a)f(b)$ whenever $\\gcd(a,b)=1$. By the Fundamental Theorem of Arithmetic every "
        "$n = p_1^{a_1}p_2^{a_2}\\cdots p_k^{a_k}$, so a multiplicative function is completely determined "
        "by its values on prime powers: $f(n)=\\prod_i f(p_i^{a_i})$."
    )
    f1, f2, f3, f4 = st.columns(4)
    cards = [
        (f1, "Prime detection", "teal", "π", r"n \text{ prime} \iff \tau(n) = 2",
         "Classifies each integer as prime or composite; 1 is neither. Reports π(N) and the density π(N)/N."),
        (f2, "Euler's totient φ(n)", "navy", "φ", r"\varphi(n) = n\prod_{p\mid n}\left(1-\tfrac{1}{p}\right)",
         "Counts 1 ≤ k ≤ n with gcd(k, n) = 1. Example: φ(12) = 4."),
        (f3, "Number of divisors τ(n)", "purple", "τ", r"\tau(n) = \prod_{i}(a_i+1)",
         "Counts the positive divisors of n. Example: τ(12) = (2+1)(1+1) = 6."),
        (f4, "Sum of divisors σ(n)", "teal", "σ", r"\sigma(n) = \prod_i \frac{p_i^{a_i+1}-1}{p_i-1}",
         "Adds the positive divisors of n. Example: σ(12) = 28."),
    ]
    for column, title, tone, icon, formula, text in cards:
        with column:
            st.markdown(card(title, f"<p>{text}</p>", icon, tone), unsafe_allow_html=True)
            st.latex(formula)

    section_title("Sieve algorithms in one picture")
    left, right = st.columns([1.05, 1])
    with left:
        st.markdown(
            "A **sieve** inverts the question *“what divides n?”* into *“which numbers does p divide?”*. "
            "Instead of factorising each integer, every prime p walks through its own multiples "
            "p, 2p, 3p, … and updates them. The grid shows 1–96 coloured by their **smallest prime factor** "
            "(spf): the linear sieve generates each composite exactly once, from its spf."
        )
        st.markdown(mini_sieve_grid_html(96), unsafe_allow_html=True)
    with right:
        st.plotly_chart(theoretical_growth_chart(1_000_000), width="stretch",
                        config=plotly_config("theoretical_growth"))

    section_title("The three implemented algorithms")
    a1, a2, a3 = st.columns(3)
    a1.markdown(card(
        "1 · Traditional (baseline)",
        "<p>Independent trial-division factorisation of every n, then closed-form formulas. "
        "Shares no work between integers.</p>", "T", "purple",
        '<span class="complexity">Time O(N√N) · Space O(N)</span>'), unsafe_allow_html=True)
    a2.markdown(card(
        "2 · Standard Sieve",
        "<p>Modified Sieve of Eratosthenes: each prime p updates φ on its multiples and τ, σ on the "
        "multiples of each prime power pᵏ.</p>", "S", "teal",
        '<span class="complexity">Time O(N log log N) · Space O(N)</span>'), unsafe_allow_html=True)
    a3.markdown(card(
        "3 · Linear Sieve (Euler)",
        "<p>Generates each composite once as i·spf, and derives φ, τ, σ from already computed values via "
        "exact recurrences. The central algorithm of SieveLab.</p>", "L", "navy",
        '<span class="complexity">Time O(N) · Space O(N)</span>'), unsafe_allow_html=True)

    section_title("Complexity comparison")
    st.markdown(html_table(
        ["Algorithm", "Time complexity", "Space complexity", "Work shared between integers", "Each composite visited"],
        [
            ["Traditional", "O(N√N)", "O(N) output", "None", "Factorised independently"],
            ["Standard Sieve", "O(N log log N)", "O(N)", "Prime multiples", "Once per distinct prime power divisor"],
            ["Linear Sieve", "O(N)", "O(N)", "Prime multiples + recurrences", "Exactly once"],
        ]), unsafe_allow_html=True)
    st.caption("Asymptotic bounds are theoretical. Which algorithm is fastest on this machine is decided "
               "experimentally on the Comparison and Benchmarking pages.")
    footer()
