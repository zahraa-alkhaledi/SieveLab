"""Page 6 — Interactive Sieve Visualization."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from algorithms.linear_sieve import linear_sieve_trace
from components.layout import callout, footer, page_header, section_title
from components.metrics import metric_row
from components.sieve_visualization import eratosthenes_player

LIN_STEP = "linear_trace_step"


def render() -> None:
    page_header("Learning", "Interactive Sieve Visualization",
                "Watch the Sieve of Eratosthenes eliminate composites, then follow the Linear Sieve as it builds "
                "every composite exactly once and derives φ, τ and σ from values it has already computed.")
    tab1, tab2 = st.tabs(["Sieve of Eratosthenes", "Linear Sieve (step by step)"])
    with tab1:
        eratosthenes_tab()
    with tab2:
        linear_tab()
    footer()


def eratosthenes_tab() -> None:
    c1, c2 = st.columns([2, 1])
    n_max = c1.slider("Range 1..N", 10, 200, 100, step=10, key="era_n")
    columns = c2.select_slider("Grid columns", [10, 12, 15, 20], value=10, key="era_cols")
    st.caption("Controls: **Start** jumps to the first prime, **Next/Previous step** move one prime at a time, "
               "**Play/Pause** animate at the chosen speed, **Reset** returns to the initial grid.")
    eratosthenes_player(n_max, columns)


def linear_tab() -> None:
    c1, _ = st.columns([2, 1])
    n_max = c1.slider("Range 2..N", 10, 120, 40, step=2, key="lin_n")
    steps = linear_sieve_trace(n_max)
    total = len(steps)
    if st.session_state.get("lin_n_prev") != n_max:
        st.session_state[LIN_STEP] = 1
        st.session_state["lin_n_prev"] = n_max

    b1, b2, b3, b4, _ = st.columns([1, 1, 1, 1, 2])
    if b1.button("⏮ Start", width="stretch", key="lin_start"):
        st.session_state[LIN_STEP] = 1
    if b2.button("◀ Previous", width="stretch", key="lin_prev"):
        st.session_state[LIN_STEP] = max(1, st.session_state[LIN_STEP] - 1)
    if b3.button("Next ▶", width="stretch", type="primary", key="lin_next"):
        st.session_state[LIN_STEP] = min(total, st.session_state[LIN_STEP] + 1)
    if b4.button("End ⏭", width="stretch", key="lin_end"):
        st.session_state[LIN_STEP] = total
    st.slider("Step", 1, total, key=LIN_STEP)

    index = st.session_state[LIN_STEP] - 1
    step = steps[index]
    is_prime = step["kind"] == "prime"
    metric_row([
        ("Current integer i", str(step["i"]), "outer loop", "navy"),
        ("Current prime p", str(step["p"]), "inner loop" if not is_prime else "new prime found", "purple"),
        ("Generated number m", str(step["m"]), "m = i · p" if not is_prime else "prime itself", "teal"),
        ("Smallest prime factor", str(step["spf"]), "spf(m)", "navy"),
        ("φ(m) · τ(m) · σ(m)", f"{step['phi']} · {step['tau']} · {step['sigma']}", "updated values", "teal"),
    ])

    if is_prime:
        callout(f"<b>Prime discovered.</b> {step['explanation']}", "teal")
    else:
        case_text = ("Case 1 — p < spf(i): coprime factors, multiply" if step["case"] == "p < spf(i)"
                     else "Case 2 — p = spf(i): raise the exponent of p, then stop the inner loop")
        callout(f"<b>{case_text}.</b> {step['explanation']}", "purple" if step["case"] == "p = spf(i)" else "info")
        section_title("Previously computed values reused")
        if step["case"] == "p < spf(i)":
            st.latex(rf"\varphi({step['m']}) = \varphi({step['i']})\,({step['p']}-1) = {step['phi_i']}\cdot{step['p'] - 1} = {step['phi']}")
            st.latex(rf"\tau({step['m']}) = \tau({step['i']})\cdot 2 = {step['tau_i']}\cdot 2 = {step['tau']}")
            st.latex(rf"\sigma({step['m']}) = \sigma({step['i']})\,(1+{step['p']}) = {step['sigma_i']}\cdot{step['p'] + 1} = {step['sigma']}")
        else:
            st.latex(rf"\varphi({step['m']}) = \varphi({step['i']})\cdot {step['p']} = {step['phi_i']}\cdot{step['p']} = {step['phi']}")
            st.latex(rf"\tau({step['m']}) = \frac{{\tau({step['i']})}}{{e+1}}\,(e+2) = {step['tau']} \quad (e = \text{{exponent of }} {step['p']} \text{{ in }} {step['i']})")
            st.latex(rf"\sigma({step['m']}) = \frac{{\sigma({step['i']})}}{{1+p+\dots+p^{{e}}}}\,(1+p+\dots+p^{{e+1}}) = {step['sigma']}")

    section_title("Trace so far")
    done = pd.DataFrame(steps[: index + 1])
    view = done[["kind", "i", "p", "m", "spf", "case", "phi", "tau", "sigma"]].rename(columns={
        "kind": "Event", "i": "i", "p": "p", "m": "Generated m", "spf": "spf(m)", "case": "Case",
        "phi": "φ(m)", "tau": "τ(m)", "sigma": "σ(m)"})
    st.dataframe(view.iloc[::-1], hide_index=True, width="stretch", height=300)

    generated = done["m"].tolist()
    remaining = n_max - 1 - len(set(generated))
    st.caption(f"{len(generated)} of {n_max - 1} integers in 2..{n_max} processed; "
               f"{remaining} still to come. Duplicates generated so far: {len(generated) - len(set(generated))}.")

    with st.expander("Why is every composite processed exactly once?", expanded=False, icon=":material/help:"):
        st.markdown(
            "Every composite $m$ has a unique smallest prime factor $p = \\operatorname{spf}(m)$, so it has a "
            "unique representation $m = i \\cdot p$ with $i = m/p$ and $\\operatorname{spf}(i) \\ge p$.\n\n"
            "* **At least once:** when the outer loop reaches this $i$, the inner loop runs over all primes "
            "$q \\le \\operatorname{spf}(i)$ in increasing order; since $p \\le \\operatorname{spf}(i)$, it reaches $p$ "
            "and writes $m$.\n"
            "* **At most once:** the inner loop *stops* after $q = \\operatorname{spf}(i)$. Any pair $(i', q)$ with "
            "$q > \\operatorname{spf}(i')$ would produce a number whose smallest prime factor is "
            "$\\operatorname{spf}(i') < q$, so it is never written by $(i', q)$ — only by its canonical pair.\n\n"
            "Hence the total number of inner-loop writes is exactly the number of composites ≤ N, and the "
            "running time is $O(N)$.")
