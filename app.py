"""
SieveLab – High-Performance Arithmetic Computing
================================================

Entry point of the Streamlit application.  Run with:

    streamlit run app.py
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="SieveLab – High-Performance Arithmetic Computing",
    page_icon=str(Path(__file__).parent / "assets" / "icon.svg"),
    layout="wide",
    initial_sidebar_state="expanded",
)

from components.layout import PAGES, load_css  # noqa: E402
from views import (  # noqa: E402
    benchmarking,
    comparison,
    computation,
    home,
    mathematical_explorer,
    research_results,
    theory,
    visualization,
)

ASSETS = Path(__file__).parent / "assets"

PAGES.update({
    "home": st.Page(home.render, title="Home / Overview", icon=":material/home:", url_path="home", default=True),
    "computation": st.Page(computation.render, title="Arithmetic Computation", icon=":material/calculate:",
                           url_path="computation"),
    "comparison": st.Page(comparison.render, title="Algorithm Comparison", icon=":material/compare_arrows:",
                          url_path="comparison"),
    "benchmarking": st.Page(benchmarking.render, title="Performance Benchmarking", icon=":material/speed:",
                            url_path="benchmarking"),
    "explorer": st.Page(mathematical_explorer.render, title="Mathematical Explorer", icon=":material/functions:",
                        url_path="explorer"),
    "visualization": st.Page(visualization.render, title="Sieve Visualization", icon=":material/grid_on:",
                             url_path="visualization"),
    "theory": st.Page(theory.render, title="Algorithm Theory", icon=":material/menu_book:", url_path="theory"),
    "results": st.Page(research_results.render, title="Research Results", icon=":material/insights:",
                       url_path="results"),
})

navigation = st.navigation({
    "Overview": [PAGES["home"]],
    "Computation": [PAGES["computation"], PAGES["comparison"], PAGES["benchmarking"]],
    "Learning": [PAGES["explorer"], PAGES["visualization"], PAGES["theory"]],
    "Research": [PAGES["results"]],
})

load_css()
st.logo(str(ASSETS / "logo.svg"), size="large", icon_image=str(ASSETS / "icon.svg"))
with st.sidebar:
    st.markdown(
        '<div class="sidebar-foot">High-Performance Sieve Framework for Multiplicative Arithmetic '
        "Functions<br>Traditional · Standard Sieve · Linear Sieve<br><br>"
        "Runs fully offline · Python " + __import__("platform").python_version() + "</div>",
        unsafe_allow_html=True,
    )

navigation.run()
