"""Dark-themed Matplotlib charts embedded in the CustomTkinter window.

Only the object-oriented ``matplotlib.figure.Figure`` API is used (no pyplot),
so figures are owned by the GUI and never open their own windows.

Layout: Random (top-left), Sorted (top-right), Reverse-Sorted (bottom,
spanning the full width). Every bar is an actual median measurement.
"""

from __future__ import annotations

import math

import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

from algorithms import ALGORITHM_NAMES
from core.benchmark import ExperimentResult
from core.dataset_generator import DISTRIBUTIONS

from gui.theme import COLORS

# Switch to a logarithmic y-axis when the slowest bar is this many times the fastest.
LOG_RATIO_THRESHOLD = 20.0

CHART_TITLES = {
    "Random": "Sorting Performance – Random Dataset",
    "Sorted": "Sorting Performance – Sorted Dataset",
    "Reverse Sorted": "Sorting Performance – Reverse-Sorted Dataset",
}

BAR_COLOR = COLORS["bar"]
FASTEST_COLOR = COLORS["success"]
FAILED_COLOR = COLORS["danger"]


def create_figure(dpi: float = 100) -> Figure:
    """Create the (empty) figure that the dashboard embeds once and reuses."""
    fig = Figure(figsize=(10, 7), dpi=dpi, facecolor=COLORS["panel"])
    fig.set_layout_engine("constrained", h_pad=0.12, w_pad=0.12, hspace=0.06, wspace=0.04)
    draw_placeholder(fig, "Select a dataset size in the sidebar to start a benchmark.")
    return fig


def draw_placeholder(fig: Figure, message: str, detail: str = "") -> None:
    fig.clear()
    ax = fig.add_subplot(111)
    ax.set_facecolor(COLORS["panel"])
    ax.axis("off")
    ax.text(0.5, 0.54, message, ha="center", va="center", color=COLORS["text"], fontsize=13)
    if detail:
        ax.text(0.5, 0.44, detail, ha="center", va="center", color=COLORS["muted"], fontsize=10)


def _format_ms(value: float) -> str:
    if value < 1:
        return f"{value:.3f}"
    if value < 100:
        return f"{value:.2f}"
    return f"{value:,.0f}"


def _axis_formatter(value: float, _pos: int) -> str:
    if value <= 0:
        return "0"
    if value >= 1:
        return f"{value:,.0f}" if value >= 10 else f"{value:g}"
    return f"{value:.2g}"


def _style_axes(ax) -> None:
    ax.set_facecolor(COLORS["panel"])
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(COLORS["border"])
    ax.tick_params(colors=COLORS["muted"], labelsize=9)
    ax.yaxis.grid(True, color=COLORS["grid"], linewidth=0.8)
    ax.set_axisbelow(True)


def _draw_distribution(ax, result: ExperimentResult, distribution: str) -> None:
    """One bar chart: the five algorithms' median times for one distribution."""
    summary = result.summary[result.summary["distribution"] == distribution]
    summary = summary.set_index("algorithm").reindex(ALGORITHM_NAMES)
    medians = summary["median_ms"].to_numpy(dtype=float)  # NaN where FAILED
    failed = (summary["status"] != "OK").to_numpy()
    valid = medians[~np.isnan(medians)]

    _style_axes(ax)
    x = np.arange(len(ALGORITHM_NAMES))
    if valid.size == 0:
        ax.text(0.5, 0.5, "No valid results", transform=ax.transAxes,
                ha="center", color=COLORS["muted"])
        return

    fastest_idx = int(np.nanargmin(medians))
    use_log = valid.min() > 0 and valid.max() / valid.min() > LOG_RATIO_THRESHOLD

    colors = [FASTEST_COLOR if i == fastest_idx else BAR_COLOR for i in range(len(x))]
    heights = np.where(np.isnan(medians), 0.0, medians)
    bars = ax.bar(x, heights, width=0.62, color=colors, edgecolor=COLORS["panel"],
                  linewidth=1.5, zorder=3)

    if use_log:
        ax.set_yscale("log")
        ax.set_ylim(valid.min() / 2.5, valid.max() * 4)
        ylabel = "Execution Time (ms, log scale)"
    else:
        ax.set_ylim(0, valid.max() * 1.22)
        ylabel = "Execution Time (ms)"
    ax.yaxis.set_major_formatter(FuncFormatter(_axis_formatter))

    for i, bar in enumerate(bars):
        if failed[i]:
            ax.annotate("FAILED", (bar.get_x() + bar.get_width() / 2, 0), xytext=(0, 6),
                        textcoords="offset points", xycoords=("data", "axes fraction"),
                        ha="center", va="bottom", fontsize=9, fontweight="bold",
                        color=FAILED_COLOR)
            continue
        is_fastest = i == fastest_idx
        label = f"{_format_ms(medians[i])} ms"
        ax.annotate(
            ("★ " if is_fastest else "") + label,
            (bar.get_x() + bar.get_width() / 2, medians[i]),
            xytext=(0, 4), textcoords="offset points", ha="center", va="bottom",
            fontsize=8.5, fontweight="bold" if is_fastest else "normal",
            color=FASTEST_COLOR if is_fastest else COLORS["text"],
        )

    ax.set_xticks(x, [name.replace(" ", "\n") for name in ALGORITHM_NAMES])
    ax.set_xlabel("Sorting Algorithm", color=COLORS["muted"], fontsize=9.5)
    ax.set_ylabel(ylabel, color=COLORS["muted"], fontsize=9.5)
    ax.set_title(CHART_TITLES[distribution], color=COLORS["text"], fontsize=12,
                 fontweight="bold", loc="left", pad=10)


def draw_experiment(fig: Figure, result: ExperimentResult) -> None:
    """Redraw the three charts for a finished experiment."""
    fig.clear()
    grid = fig.add_gridspec(2, 2)
    axes = {
        "Random": fig.add_subplot(grid[0, 0]),
        "Sorted": fig.add_subplot(grid[0, 1]),
        "Reverse Sorted": fig.add_subplot(grid[1, :]),
    }
    for distribution in DISTRIBUTIONS:
        _draw_distribution(axes[distribution], result, distribution)

    # Figure-level legend explaining the highlight, top-left, clear of every bar label.
    fig.legend(
        handles=[
            Patch(color=FASTEST_COLOR, label="Fastest algorithm (lowest median)"),
            Patch(color=BAR_COLOR, label="Other algorithms"),
        ],
        loc="outside upper left", ncols=2, frameon=False, fontsize=9,
        labelcolor=COLORS["muted"],
    )
    fig.text(0.995, 0.995, f"n = {result.size:,} elements · median of {result.repetitions} runs",
             color=COLORS["muted"], fontsize=9.5, ha="right", va="top")


def figure_dpi(scaling: float) -> float:
    """Figure DPI matching the window's display scaling."""
    return 100 * (scaling if math.isfinite(scaling) and scaling > 0 else 1.0)
