"""
Interactive Plotly charts used throughout SieveLab.

Design rules: one y-axis per chart, recessive grid, 2px lines with >= 8px markers,
a fixed colour per algorithm (never re-assigned by rank), legends always shown
for multi-series charts, hover tooltips on every mark.  Every chart can be
downloaded as a PNG through the camera icon in its toolbar (works offline).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from algorithms import ALGORITHMS

INK = "#1E293B"
MUTED = "#64748B"
GRID = "#E9EEF5"
FONT = "Segoe UI, Inter, system-ui, sans-serif"
ALGO_COLORS = {spec.name: spec.color for spec in ALGORITHMS.values()}
ALGO_ORDER = [spec.name for spec in ALGORITHMS.values()]
SYMBOLS = {ALGO_ORDER[0]: "circle", ALGO_ORDER[1]: "square", ALGO_ORDER[2]: "diamond"}


def plotly_config(filename: str) -> dict:
    """Streamlit/Plotly config: PNG export at 2x resolution, no Plotly logo."""
    return {
        "displaylogo": False,
        "toImageButtonOptions": {"format": "png", "filename": filename, "scale": 2},
        "modeBarButtonsToRemove": ["lasso2d", "select2d"],
    }


def _style(fig: go.Figure, title: str, x_title: str, y_title: str,
           log_x: bool = False, log_y: bool = False, height: int = 420) -> go.Figure:
    fig.update_layout(
        title={"text": title, "x": 0, "xanchor": "left", "font": {"size": 16, "color": "#0B2545"}},
        font={"family": FONT, "color": INK, "size": 13},
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        height=height,
        margin={"l": 64, "r": 24, "t": 64, "b": 56},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.0, "xanchor": "right", "x": 1,
                "bgcolor": "rgba(0,0,0,0)"},
        hoverlabel={"bgcolor": "#FFFFFF", "bordercolor": GRID, "font": {"color": INK}},
        hovermode="closest",
    )
    axis = {"gridcolor": GRID, "zeroline": False, "linecolor": "#CBD5E1", "ticks": "outside",
            "tickcolor": "#CBD5E1", "title_font": {"color": MUTED}}
    fig.update_xaxes(title_text=x_title, type="log" if log_x else "-", **axis)  # "-" = auto (keeps categories)
    fig.update_yaxes(title_text=y_title, type="log" if log_y else "linear", **axis)
    return fig


def _completed(summary: pd.DataFrame) -> pd.DataFrame:
    if summary is None or summary.empty:
        return pd.DataFrame()
    return summary[summary["status"] == "Completed"].copy()


def _ordered_algorithms(frame: pd.DataFrame) -> list[str]:
    return [name for name in ALGO_ORDER if name in set(frame["algorithm"])]


# --------------------------------------------------------------------------- #
# Benchmark charts
# --------------------------------------------------------------------------- #
def time_vs_size(summary: pd.DataFrame, log_x: bool = True, log_y: bool = True) -> go.Figure:
    """1. Mean execution time vs input size (error bars = ±1 sample std)."""
    data = _completed(summary)
    fig = go.Figure()
    for name in _ordered_algorithms(data):
        part = data[data["algorithm"] == name].sort_values("n")
        fig.add_trace(go.Scatter(
            x=part["n"], y=part["mean_s"], name=name, mode="lines+markers",
            line={"color": ALGO_COLORS[name], "width": 2},
            marker={"size": 9, "symbol": SYMBOLS[name], "line": {"color": "#fff", "width": 2}},
            error_y={"type": "data", "array": part["std_s"], "visible": True, "thickness": 1.2,
                     "color": ALGO_COLORS[name]},
            customdata=np.stack([part["median_s"], part["std_s"]], axis=-1),
            hovertemplate=("<b>%{fullData.name}</b><br>N = %{x:,}<br>Mean = %{y:.6f} s"
                           "<br>Median = %{customdata[0]:.6f} s<br>Std = %{customdata[1]:.2e} s<extra></extra>"),
        ))
    return _style(fig, "Execution time vs. input size", "Input size N", "Mean execution time (s)", log_x, log_y)


def memory_vs_size(summary: pd.DataFrame, log_x: bool = True, log_y: bool = True) -> go.Figure:
    """2. Peak allocated memory (tracemalloc) vs input size."""
    data = _completed(summary)
    fig = go.Figure()
    for name in _ordered_algorithms(data):
        part = data[data["algorithm"] == name].sort_values("n")
        fig.add_trace(go.Scatter(
            x=part["n"], y=part["peak_memory_mib"], name=name, mode="lines+markers",
            line={"color": ALGO_COLORS[name], "width": 2},
            marker={"size": 9, "symbol": SYMBOLS[name], "line": {"color": "#fff", "width": 2}},
            hovertemplate="<b>%{fullData.name}</b><br>N = %{x:,}<br>Peak = %{y:.3f} MiB<extra></extra>",
        ))
    return _style(fig, "Peak allocated memory vs. input size", "Input size N", "Peak allocated memory (MiB)", log_x, log_y)


def _bar_by_size(summary: pd.DataFrame, column: str, title: str, y_title: str, fmt: str,
                 reference_line: float | None = None) -> go.Figure:
    data = _completed(summary)
    data = data[data["algorithm_key"] != "traditional"].dropna(subset=[column])
    fig = go.Figure()
    for name in _ordered_algorithms(data):
        part = data[data["algorithm"] == name].sort_values("n")
        fig.add_trace(go.Bar(
            x=[f"{n:,}" for n in part["n"]], y=part[column], name=name,
            marker={"color": ALGO_COLORS[name], "cornerradius": 4},
            hovertemplate=f"<b>%{{fullData.name}}</b><br>N = %{{x}}<br>{y_title} = %{{y:{fmt}}}<extra></extra>",
        ))
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.08)
    if reference_line is not None:
        fig.add_hline(y=reference_line, line={"color": MUTED, "width": 1, "dash": "dot"},
                      annotation_text="Baseline (Traditional)", annotation_font_color=MUTED)
    return _style(fig, title, "Input size N", y_title)


def speedup_chart(summary: pd.DataFrame) -> go.Figure:
    """3. Speedup = Traditional time / Optimised time."""
    return _bar_by_size(summary, "speedup_vs_traditional", "Speedup relative to the Traditional algorithm",
                        "Speedup (×)", ".2f", reference_line=1.0)


def reduction_chart(summary: pd.DataFrame) -> go.Figure:
    """4. Execution-time reduction percentage."""
    return _bar_by_size(summary, "time_reduction_pct", "Execution-time reduction vs. Traditional",
                        "Time reduction (%)", ".1f", reference_line=0.0)


def scalability_chart(summary: pd.DataFrame, log_x: bool = True) -> go.Figure:
    """5. Scalability: mean time per processed integer (µs). Flat = linear scaling."""
    data = _completed(summary)
    fig = go.Figure()
    for name in _ordered_algorithms(data):
        part = data[data["algorithm"] == name].sort_values("n")
        fig.add_trace(go.Scatter(
            x=part["n"], y=part["time_per_integer_us"], name=name, mode="lines+markers",
            line={"color": ALGO_COLORS[name], "width": 2},
            marker={"size": 9, "symbol": SYMBOLS[name], "line": {"color": "#fff", "width": 2}},
            hovertemplate="<b>%{fullData.name}</b><br>N = %{x:,}<br>%{y:.4f} µs per integer<extra></extra>",
        ))
    return _style(fig, "Scalability: time per integer (a flat line means linear scaling)",
                  "Input size N", "Mean time per integer (µs)", log_x, False)


def distribution_chart(raw: pd.DataFrame, n_value: int) -> go.Figure:
    """6. Distribution of the individual repetition times at one input size."""
    fig = go.Figure()
    part = raw[raw["n"] == n_value] if raw is not None and not raw.empty else pd.DataFrame()
    for name in _ordered_algorithms(part) if not part.empty else []:
        values = part[part["algorithm"] == name]["time_s"]
        fig.add_trace(go.Box(
            y=values, name=name, boxpoints="all", jitter=0.35, pointpos=0,
            marker={"color": ALGO_COLORS[name], "size": 8, "line": {"color": "#fff", "width": 1}},
            line={"color": ALGO_COLORS[name], "width": 2}, fillcolor="rgba(0,0,0,0)",
            hovertemplate="<b>%{x}</b><br>%{y:.6f} s<extra></extra>",
        ))
    return _style(fig, f"Execution-time distribution across repetitions (N = {n_value:,})",
                  "Algorithm", "Execution time (s)")


def theoretical_growth_chart(n_max: int = 1_000_000, log_y: bool = True) -> go.Figure:
    """7. Theoretical operation-count growth, normalised so that all curves equal 1 at N = 10."""
    n = np.unique(np.logspace(1, math.log10(max(n_max, 100)), 200).astype(int))
    ref = 10.0
    curves = {
        ALGO_ORDER[0] + "  O(N√N)": (n * np.sqrt(n)) / (ref * math.sqrt(ref)),
        ALGO_ORDER[1] + "  O(N log log N)": (n * np.log(np.log(n))) / (ref * math.log(math.log(ref))),
        ALGO_ORDER[2] + "  O(N)": n / ref,
    }
    fig = go.Figure()
    for (label, values), name in zip(curves.items(), ALGO_ORDER):
        fig.add_trace(go.Scatter(
            x=n, y=values, name=label, mode="lines", line={"color": ALGO_COLORS[name], "width": 2},
            hovertemplate=f"<b>{label}</b><br>N = %{{x:,}}<br>relative cost = %{{y:,.1f}}<extra></extra>",
        ))
    return _style(fig, "Theoretical complexity growth (normalised to 1 at N = 10)",
                  "Input size N", "Relative operation count", True, log_y)


# --------------------------------------------------------------------------- #
# Single-size comparison charts
# --------------------------------------------------------------------------- #
def comparison_bar(table: pd.DataFrame, column: str, title: str, y_title: str, fmt: str = ".4f",
                   log_y: bool = False) -> go.Figure:
    fig = go.Figure()
    for _, row in table.iterrows():
        name = row["Algorithm"]
        fig.add_trace(go.Bar(
            x=[name], y=[row[column]], name=name, marker={"color": ALGO_COLORS[name], "cornerradius": 4},
            text=[format(row[column], fmt)], textposition="outside", textfont={"color": INK},
            hovertemplate=f"<b>{name}</b><br>{y_title} = %{{y:{fmt}}}<extra></extra>",
        ))
    fig.update_layout(showlegend=False, bargap=0.45)
    return _style(fig, title, "", y_title, False, log_y, height=360)


# --------------------------------------------------------------------------- #
# Static export (Matplotlib) – a combined PNG for reports
# --------------------------------------------------------------------------- #
def matplotlib_summary_png(summary: pd.DataFrame) -> bytes:
    """Render time and memory vs N side by side as a PNG (for reports/slides)."""
    import io

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = _completed(summary)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), dpi=150)
    for name in _ordered_algorithms(data):
        part = data[data["algorithm"] == name].sort_values("n")
        marker = {"circle": "o", "square": "s", "diamond": "D"}[SYMBOLS[name]]
        axes[0].errorbar(part["n"], part["mean_s"], yerr=part["std_s"], label=name, color=ALGO_COLORS[name],
                         marker=marker, linewidth=2, markersize=6, capsize=3)
        axes[1].plot(part["n"], part["peak_memory_mib"], label=name, color=ALGO_COLORS[name],
                     marker=marker, linewidth=2, markersize=6)
    for ax, title, ylabel in ((axes[0], "Execution time vs. N", "Mean time (s)"),
                              (axes[1], "Peak allocated memory vs. N", "Peak memory (MiB)")):
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(title, loc="left", fontsize=12, color="#0B2545")
        ax.set_xlabel("Input size N")
        ax.set_ylabel(ylabel)
        ax.grid(True, which="major", color=GRID)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png")
    plt.close(fig)
    return buffer.getvalue()
