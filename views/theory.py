"""Page 7 — Algorithm Theory."""

from __future__ import annotations

import inspect

import streamlit as st

from algorithms import linear_sieve, standard_sieve, traditional
from components.layout import footer, html_table, page_header, section_title

TRADITIONAL_PSEUDOCODE = """\
TRADITIONAL(N):
    for n ← 1 to N:
        m ← n;  φ ← n;  τ ← 1;  σ ← 1
        d ← 2
        while d·d ≤ m:                       ▷ trial division
            if d divides m:
                a ← 0
                while d divides m:  m ← m / d;  a ← a + 1
                φ ← φ − φ/d
                τ ← τ · (a + 1)
                σ ← σ · (d^(a+1) − 1)/(d − 1)
            d ← next candidate (2, 3, 5, 7, 9, …)
        if m > 1:                            ▷ one prime factor > √n remains
            φ ← φ − φ/m;  τ ← 2τ;  σ ← σ(1 + m)
        isPrime[n] ← (n > 1 and no divisor ≤ √n was found)
        store φ, τ, σ for n
"""

STANDARD_PSEUDOCODE = """\
STANDARD-SIEVE(N):
    composite[1..N] ← false;  φ[n] ← n;  τ[n] ← 1;  σ[n] ← 1
    for p ← 2 to N:
        if composite[p]: continue            ▷ p is prime
        for m ← p², p²+p, …, ≤ N:  composite[m] ← true
        for m ← p, 2p, …, ≤ N:   φ[m] ← φ[m] − φ[m]/p
        q ← p;  k ← 1;  S_prev ← 1;  S ← 1 + p
        while q ≤ N:                         ▷ prime powers q = p^k
            for m ← q, 2q, …, ≤ N:
                τ[m] ← τ[m] / k · (k + 1)
                σ[m] ← σ[m] / S_prev · S
            q ← q·p;  k ← k + 1;  S_prev ← S;  S ← S·p + 1
    isPrime[n] ← (n ≥ 2 and not composite[n])
"""

LINEAR_PSEUDOCODE = """\
LINEAR-SIEVE(N):
    spf[1..N] ← 0;  primes ← [ ];  φ[1] ← τ[1] ← σ[1] ← 1
    for i ← 2 to N:
        if spf[i] = 0:                        ▷ i is prime
            spf[i] ← i;  append i to primes
            φ[i] ← i − 1;  τ[i] ← 2;  σ[i] ← i + 1;  e[i] ← 1;  g[i] ← 1 + i
        for each p in primes, in increasing order:
            if p > spf[i] or i·p > N: break
            m ← i·p;  spf[m] ← p
            if p = spf[i]:                    ▷ Case 2: p already divides i
                φ[m] ← φ[i]·p
                e[m] ← e[i] + 1;   τ[m] ← τ[i] / (e[i] + 1) · (e[m] + 1)
                g[m] ← g[i]·p + 1; σ[m] ← σ[i] / g[i] · g[m]
                break                         ▷ guarantees each m is generated once
            else:                             ▷ Case 1: gcd(i, p) = 1
                φ[m] ← φ[i]·(p − 1)
                e[m] ← 1;  τ[m] ← 2·τ[i]
                g[m] ← 1 + p;  σ[m] ← σ[i]·(1 + p)
"""


def _subheading(text: str) -> None:
    st.markdown(f"##### {text}")


def render() -> None:
    page_header("Learning", "Algorithm Theory",
                "Definitions, mathematical foundations, pseudocode, complexity analysis and the actual source code "
                "of the three algorithms implemented in SieveLab.")

    section_title("From prime factorisation to sieves")
    st.markdown(
        "**Fundamental Theorem of Arithmetic.** Every integer $n>1$ has a unique factorisation "
        "$n=p_1^{a_1}\\cdots p_k^{a_k}$. A function $f$ is *multiplicative* if $f(1)=1$ and $f(ab)=f(a)f(b)$ for "
        "$\\gcd(a,b)=1$; then $f(n)=\\prod_i f(p_i^{a_i})$, so it is enough to know $f$ on prime powers:"
    )
    st.latex(r"\varphi(p^a)=p^{a}-p^{a-1},\qquad \tau(p^a)=a+1,\qquad \sigma(p^a)=1+p+\dots+p^a=\frac{p^{a+1}-1}{p-1}.")
    st.markdown(
        "The three algorithms differ only in **how they discover the prime-power structure of every n ≤ N**:\n\n"
        "1. **Traditional** — rediscovers it for each n by trial division (no sharing).\n"
        "2. **Standard sieve** — each prime p *pushes* its contribution to all of its multiples.\n"
        "3. **Linear sieve** — each n *pulls* its values from a smaller, already-solved number "
        "$i = n/\\operatorname{spf}(n)$ through a recurrence; every n is touched a constant number of times."
    )

    tabs = st.tabs(["Traditional algorithm", "Standard sieve", "Linear sieve", "Comparison"])

    with tabs[0]:
        _subheading("Definition and main idea")
        st.markdown("For each $n \\le N$ independently, find its prime factorisation by **trial division** "
                    "(divide by 2, 3, 5, 7, … while $d^2 \\le m$) and evaluate the closed-form formulas.")
        _subheading("Mathematical foundation")
        st.markdown("If $n$ is composite it has a prime factor $\\le\\sqrt n$; after removing all factors "
                    "$\\le\\sqrt m$, any remainder $m>1$ is prime. Then:")
        st.latex(r"\varphi(n)=n\prod_{p\mid n}\Bigl(1-\frac1p\Bigr),\quad \tau(n)=\prod(a_i+1),\quad "
                 r"\sigma(n)=\prod\frac{p_i^{a_i+1}-1}{p_i-1}")
        _subheading("Step-by-step procedure and pseudocode")
        st.code(TRADITIONAL_PSEUDOCODE, language="text")
        _subheading("Complexity")
        st.markdown("Factorising $n$ costs $O(\\sqrt n)$ divisions in the worst case (when $n$ is prime or has a "
                    "large prime factor). Summing, $\\sum_{n\\le N}\\sqrt n = \\Theta(N^{3/2})$, so the time is "
                    "**O(N√N)**; since about $N/\\ln N$ integers are prime, the bound is tight up to a log factor. "
                    "Space: **O(N)** for the output arrays, $O(\\log n)$ extra per integer.")
        _subheading("Advantages · Limitations · Applications")
        st.markdown("- ✅ Simple, needs no shared memory, works for a single arbitrary n, trivially parallel.\n"
                    "- ❌ Redundant: the same primes are tested again for every n; super-linear growth.\n"
                    "- Applications: evaluating φ, τ, σ for a *few* large numbers; reference implementation for testing.")
        _subheading("Worked example: n = 12")
        st.markdown("12 ÷ 2 = 6, 6 ÷ 2 = 3 → exponent of 2 is 2; now $3^2 > 3$, so the remainder 3 is prime. "
                    "$12 = 2^2\\cdot 3$, φ = 12·(1/2)·(2/3) = 4, τ = 3·2 = 6, σ = 7·4 = 28.")
        _subheading("Implementation (algorithms/traditional.py)")
        st.code(inspect.getsource(traditional.compute_traditional), language="python")

    with tabs[1]:
        _subheading("Definition and main idea")
        st.markdown("A modification of the **Sieve of Eratosthenes**. When the sweep reaches an unmarked p, p is "
                    "prime; p then updates φ on all its multiples, and τ, σ on the multiples of each prime power "
                    "$p^k$ — so the information *‘p divides m’* is produced once and shared by all m.")
        _subheading("Mathematical foundation")
        st.markdown("Starting from φ[m] = m, applying $φ[m] \\leftarrow φ[m] - φ[m]/p$ once for each distinct "
                    "prime $p\\mid m$ multiplies by $(1-1/p)$ exactly (the division is exact at every stage). "
                    "For τ and σ, after the pass for $p^k$ the factor contributed by p must change from "
                    "$k$ to $k+1$ (resp. from $S_{k-1}$ to $S_k$, $S_k=1+p+\\dots+p^k$), which is an exact "
                    "integer update because the old factor is present in the product:")
        st.latex(r"\tau[m]\leftarrow \frac{\tau[m]}{k}(k+1),\qquad \sigma[m]\leftarrow\frac{\sigma[m]}{S_{k-1}}S_k\qquad(p^k\mid m).")
        _subheading("Step-by-step procedure and pseudocode")
        st.code(STANDARD_PSEUDOCODE, language="text")
        _subheading("Complexity")
        st.markdown("Prime p touches $N/p + N/p^2 + \\dots \\le N/(p-1)$ cells. By **Mertens' second theorem** "
                    "$\\sum_{p\\le N} 1/p = \\ln\\ln N + M + o(1)$, so the total work is "
                    "$N\\ln\\ln N + O(N)$ = **O(N log log N)**. The composite marking starting at $p^2$ has the same "
                    "bound. Space: **O(N)** (one flag byte plus one 8-byte value per requested function per integer).")
        _subheading("Advantages · Limitations · Applications")
        st.markdown("- ✅ Simple loops with very regular, cache-friendly strides; for prime detection alone "
                    "the inner loop does almost nothing per step and is often the fastest in practice.\n"
                    "- ❌ A composite with several distinct prime factors is visited several times (log log N "
                    "overhead); needs separate passes per prime power for τ and σ.\n"
                    "- Applications: prime tables, totient tables in competitive programming and cryptography "
                    "preprocessing, Project-Euler-style range computations.")
        _subheading("Worked example: N = 12")
        st.markdown("p = 2: φ[2,4,…,12] halved → φ[12] = 6; passes for 2, 4, 8 update τ, σ (τ[12]: 1→2→3). "
                    "p = 3: φ[12] = 6 − 6/3 = 4; τ[12] = 3·2 = 6; σ[12] = 7·4 = 28. "
                    "Primes ≤ 12: 2, 3, 5, 7, 11.")
        _subheading("Implementation (algorithms/standard_sieve.py)")
        st.code(inspect.getsource(standard_sieve.compute_standard_sieve), language="python")

    with tabs[2]:
        _subheading("Definition and main idea")
        st.markdown("**Euler's (linear) sieve** iterates $i = 2..N$ and, for each prime $p \\le \\operatorname{spf}(i)$, "
                    "marks $m=i\\cdot p$ with $\\operatorname{spf}(m)=p$. Because $m$ has the unique representation "
                    "$m = (m/\\operatorname{spf}(m))\\cdot\\operatorname{spf}(m)$, every composite is generated **exactly once**. "
                    "At that moment $i < m$ is already fully solved, so φ(m), τ(m), σ(m) follow from φ(i), τ(i), σ(i).")
        _subheading("Mathematical foundation — recurrences")
        st.markdown("**Case 1:** $p < \\operatorname{spf}(i)$, hence $\\gcd(i,p)=1$ and multiplicativity gives")
        st.latex(r"\varphi(ip)=\varphi(i)(p-1),\quad \tau(ip)=2\,\tau(i),\quad \sigma(ip)=\sigma(i)(1+p).")
        st.markdown("**Case 2:** $p = \\operatorname{spf}(i)$. Write $i = p^{e} r$ with $p\\nmid r$. Then $ip = p^{e+1} r$ and")
        st.latex(r"\varphi(ip)=\varphi(i)\,p,\qquad \tau(ip)=\frac{\tau(i)}{e+1}(e+2),\qquad "
                 r"\sigma(ip)=\frac{\sigma(i)}{G_e}\,G_{e+1},\quad G_e = 1+p+\dots+p^{e},\; G_{e+1}=pG_e+1.")
        st.markdown("The auxiliary arrays store $e$ (exponent of spf) and $G_e$ (geometric sum) for every n, "
                    "so each update is $O(1)$. φ needs no auxiliary array because "
                    "$\\varphi(p^{e+1}r)=p\\,\\varphi(p^e r)$ for $e\\ge1$.")
        _subheading("Step-by-step procedure and pseudocode")
        st.code(LINEAR_PSEUDOCODE, language="text")
        _subheading("Complexity")
        st.markdown("Each inner-loop iteration writes a new composite; each composite is written once (see the "
                    "proof on the Visualization page), so the inner loop runs fewer than N times in total, and the "
                    "outer loop N times: **O(N)** time. Space: **O(N)** — spf (4 bytes), φ, τ, σ, G (8 bytes "
                    "each), exponent (1 byte) per integer, plus the list of π(N) ≈ N/ln N primes.")
        _subheading("Advantages · Limitations · Applications")
        st.markdown("- ✅ Optimal asymptotic time; unified computation of all functions in one pass; yields the "
                    "spf table, which allows O(log n) factorisation of any n ≤ N afterwards.\n"
                    "- ❌ More memory than the standard sieve (spf and auxiliary arrays); each step does more work "
                    "(a data-dependent inner loop over the prime list), so for *prime detection only* the "
                    "standard sieve can be faster in practice.\n"
                    "- Applications: precomputing multiplicative functions (Möbius, φ, divisor functions) for "
                    "Dirichlet convolutions, number-theoretic transforms, and range queries.")
        _subheading("Worked example: obtaining 12")
        st.markdown("12 = 6·2 with spf(6) = 2 = p → Case 2 with i = 6 (e = 1, G₁ = 3): "
                    "φ(12) = φ(6)·2 = 2·2 = 4; τ(12) = τ(6)/2·3 = 4/2·3 = 6; G₂ = 3·2+1 = 7; "
                    "σ(12) = σ(6)/3·7 = 12/3·7 = 28. The pair (i = 4, p = 3) is never used, because 3 > spf(4) = 2.")
        _subheading("Implementation (algorithms/linear_sieve.py)")
        st.code(inspect.getsource(linear_sieve.compute_linear_sieve), language="python")

    with tabs[3]:
        st.markdown(html_table(
            ["Aspect", "Traditional", "Standard sieve", "Linear sieve"],
            [
                ["Paradigm", "Per-integer factorisation", "Push: prime → its multiples", "Pull: m from i = m/spf(m)"],
                ["Time complexity", "O(N√N)", "O(N log log N)", "O(N)"],
                ["Space complexity", "O(N) output", "O(N)", "O(N) (more auxiliary arrays)"],
                ["Visits of composite m", "1 (but O(√m) work)", "Once per prime power dividing m", "Exactly once, O(1) work"],
                ["Reuse of previous results", "None", "Partial (prime multiples)", "Full (recurrences)"],
                ["Extra output", "—", "Prime flags", "Prime list + spf table"],
                ["Best use", "Few large n", "Prime tables; simple φ", "All multiplicative functions over a range"],
            ]), unsafe_allow_html=True)
        st.markdown("")
        st.markdown("**Theory versus practice.** Asymptotic notation hides constant factors. In CPython every "
                    "loop iteration has a significant fixed cost, so an algorithm doing *fewer but heavier* "
                    "iterations can lose to one doing *more but lighter* iterations at practical N. The "
                    "Comparison and Benchmarking pages measure this directly on your machine.")
    footer()
