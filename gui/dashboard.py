"""Main workspace: header, statistic cards, embedded charts and results table."""

from __future__ import annotations

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from algorithms import ALGORITHM_NAMES
from core.benchmark import ExperimentResult
from core.dataset_generator import DISTRIBUTIONS
from visualization import create_figure, draw_experiment, draw_placeholder, figure_dpi

from .statistics import ResultsTable, StatCard, format_ms
from .theme import COLORS, FONT_FAMILY

CHART_HEIGHT = 640  # logical pixels; the workspace scrolls to the table below


class Dashboard(ctk.CTkScrollableFrame):
    """Scrollable main content area (≈70% of the window width)."""

    def __init__(self, master, scaling: float = 1.0) -> None:
        super().__init__(master, corner_radius=0, fg_color=COLORS["bg"],
                         scrollbar_button_color=COLORS["border"],
                         scrollbar_button_hover_color=COLORS["bar"])
        self.grid_columnconfigure(0, weight=1)
        pad = {"padx": (28, 20)}

        # ---- header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(26, 14), **pad)
        header.grid_columnconfigure(0, weight=1)
        self._title = ctk.CTkLabel(header, text="No dataset selected", anchor="w",
                                   font=ctk.CTkFont(FONT_FAMILY, 26, "bold"),
                                   text_color=COLORS["text"])
        self._title.grid(row=0, column=0, sticky="ew")
        self._badge = ctk.CTkLabel(header, text="  READY  ", corner_radius=8, height=28,
                                   font=ctk.CTkFont(FONT_FAMILY, 11, "bold"),
                                   fg_color=COLORS["panel_alt"], text_color=COLORS["muted"])
        self._badge.grid(row=0, column=1, sticky="e")
        self._description = ctk.CTkLabel(
            header, anchor="w", justify="left", wraplength=880,
            font=ctk.CTkFont(FONT_FAMILY, 13), text_color=COLORS["muted"],
            text="Choose a dataset size in the sidebar. All five algorithms are then benchmarked "
                 "automatically on the Random, Sorted and Reverse-Sorted datasets.",
        )
        self._description.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))

        # ---- text-style statistics
        cards = ctk.CTkFrame(self, fg_color="transparent")
        cards.grid(row=1, column=0, sticky="ew", pady=(0, 16), **pad)
        cards.grid_columnconfigure(0, weight=1)
        self.cards: dict[str, StatCard] = {}
        for i, title in enumerate(
            ["Dataset Size", "Fastest Algorithm", "Slowest Algorithm", "Average Execution Time"]
        ):
            card = StatCard(cards, title)
            card.grid(row=i, column=0, sticky="ew", pady=2)
            self.cards[title] = card

        # ---- charts (Matplotlib embedded with FigureCanvasTkAgg)
        chart_panel = ctk.CTkFrame(self, fg_color=COLORS["panel"], corner_radius=12,
                                   border_width=1, border_color=COLORS["border"])
        chart_panel.grid(row=2, column=0, sticky="ew", pady=(0, 16), **pad)
        self.figure = create_figure(dpi=figure_dpi(scaling))
        self.canvas = FigureCanvasTkAgg(self.figure, master=chart_panel)
        widget = self.canvas.get_tk_widget()
        widget.configure(height=int(CHART_HEIGHT * scaling), bg=COLORS["panel"],
                         highlightthickness=0)
        widget.pack(fill="both", expand=True, padx=10, pady=10)
        self.canvas.draw_idle()

        # ---- table
        self.table = ResultsTable(self)
        self.table.grid(row=3, column=0, sticky="ew", pady=(0, 28), **pad)

    # ------------------------------------------------------------------ states

    def _set_badge(self, text: str, color: str) -> None:
        self._badge.configure(text=f"  {text}  ", text_color=color)

    def show_running(self, size: int, total_runs: int) -> None:
        self._title.configure(text=f"{size:,} Elements")
        self._set_badge("RUNNING", COLORS["warning"])
        self._description.configure(
            text=f"Benchmarking 5 algorithms × 3 distributions × 3 repetitions = {total_runs} "
                 f"timed runs on the pre-generated {size:,}-element datasets…"
        )
        self.cards["Dataset Size"].set(f"{size:,}", "elements per dataset")
        for title in ("Fastest Algorithm", "Slowest Algorithm", "Average Execution Time"):
            self.cards[title].set("…", "measuring")
        self.table.clear()
        draw_placeholder(self.figure, f"Benchmarking {size:,} elements…",
                         "The charts appear as soon as all runs have finished.")
        self.canvas.draw_idle()

    def show_progress(self, algorithm: str, distribution: str, repetition: int) -> None:
        draw_placeholder(
            self.figure, f"Running {algorithm} on the {distribution} dataset",
            f"repetition {repetition} of 3 — the interface stays responsive",
        )
        self.canvas.draw_idle()

    def show_result(self, result: ExperimentResult, csv_name: str) -> None:
        failed = result.failed()
        self._set_badge("COMPLETED" if failed.empty else "COMPLETED WITH FAILURES",
                        COLORS["success"] if failed.empty else COLORS["danger"])
        note = (
            "All outputs verified as correctly sorted."
            if failed.empty
            else "FAILED (excluded): " + ", ".join(
                f"{r.algorithm} / {r.distribution}" for r in failed.itertuples())
        )
        self._description.configure(
            text=f"{len(result.raw)} timed runs in {result.duration_s:.1f} s on the Random, "
                 f"Sorted and Reverse-Sorted datasets ({result.size:,} elements each). "
                 f"Bars show the median of {result.repetitions} runs. {note} "
                 f"Saved to {csv_name}."
        )

        ranking = result.overall_ranking()
        self.cards["Dataset Size"].set(f"{result.size:,}", "elements × 3 distributions")
        if not ranking.empty:
            self.cards["Fastest Algorithm"].set(
                ranking.index[0], f"avg. median {format_ms(ranking.iloc[0])}", COLORS["success"])
            self.cards["Slowest Algorithm"].set(
                ranking.index[-1], f"avg. median {format_ms(ranking.iloc[-1])}", COLORS["danger"])
        else:
            self.cards["Fastest Algorithm"].set("—", "no valid results")
            self.cards["Slowest Algorithm"].set("—", "no valid results")
        valid = result.median_table().notna().to_numpy().sum()
        self.cards["Average Execution Time"].set(
            format_ms(result.average_time_ms()),
            f"mean of {valid} of {len(ALGORITHM_NAMES) * len(DISTRIBUTIONS)} median times",
        )

        draw_experiment(self.figure, result)
        self.canvas.draw_idle()
        self.table.update_results(result)

    def show_error(self, message: str) -> None:
        self._set_badge("ERROR", COLORS["danger"])
        self._description.configure(text=message)
        draw_placeholder(self.figure, "The benchmark failed", message)
        self.canvas.draw_idle()
