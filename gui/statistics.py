"""Statistic cards and the median-time comparison table."""

from __future__ import annotations

import math

import customtkinter as ctk

from algorithms import ALGORITHM_NAMES
from core.benchmark import ExperimentResult
from core.dataset_generator import DISTRIBUTIONS

from .theme import COLORS, FONT_FAMILY


def format_ms(value: float) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    if value < 1:
        return f"{value:.3f} ms"
    if value < 1000:
        return f"{value:,.2f} ms"
    return f"{value:,.0f} ms"


class StatCard(ctk.CTkFrame):
    """Compact text-style statistic without a card container."""

    def __init__(self, master, title: str) -> None:
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(self, text=title + ":", anchor="w", text_color=COLORS["muted"],
                     font=ctk.CTkFont(FONT_FAMILY, 12, "bold")).grid(
            row=0, column=0, sticky="w")
        self._value = ctk.CTkLabel(self, text="—", anchor="w", text_color=COLORS["text"],
                                   font=ctk.CTkFont(FONT_FAMILY, 13, "bold"))
        self._value.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self._sub = ctk.CTkLabel(self, text=" ", anchor="w", text_color=COLORS["muted"],
                                 font=ctk.CTkFont(FONT_FAMILY, 12))
        self._sub.grid(row=0, column=2, sticky="w", padx=(8, 0))

    def set(self, value: str, sub: str = " ", color: str | None = None) -> None:
        self._value.configure(text=value, text_color=color or COLORS["text"])
        self._sub.configure(text=sub)


class ResultsTable(ctk.CTkFrame):
    """Median times per algorithm and distribution, plus fastest / slowest summary."""

    HEADERS = ["Algorithm", "Random (ms)", "Sorted (ms)", "Reverse Sorted (ms)"]

    def __init__(self, master) -> None:
        super().__init__(master, fg_color=COLORS["panel"], corner_radius=12,
                         border_width=1, border_color=COLORS["border"])
        for c in range(4):
            self.grid_columnconfigure(c, weight=2 if c == 0 else 1, uniform="table")

        ctk.CTkLabel(self, text="Benchmark Statistics — median execution time", anchor="w",
                     font=ctk.CTkFont(FONT_FAMILY, 15, "bold"), text_color=COLORS["text"]).grid(
            row=0, column=0, columnspan=4, sticky="ew", padx=18, pady=(14, 2))
        self._caption = ctk.CTkLabel(
            self, anchor="w", font=ctk.CTkFont(FONT_FAMILY, 11), text_color=COLORS["muted"],
            text="Green = fastest, red = slowest in each column. Failed runs are excluded.",
        )
        self._caption.grid(row=1, column=0, columnspan=4, sticky="ew", padx=18, pady=(0, 8))

        for c, header in enumerate(self.HEADERS):
            ctk.CTkLabel(self, text=header, anchor="w" if c == 0 else "e",
                         font=ctk.CTkFont(FONT_FAMILY, 12, "bold"), text_color=COLORS["muted"],
                         fg_color=COLORS["panel_alt"], height=34).grid(
                row=2, column=c, sticky="ew",
                padx=(14, 0) if c == 0 else ((0, 14) if c == 3 else 0),
                ipadx=14)

        self._cells: dict[tuple[str, str], ctk.CTkLabel] = {}
        for r, algorithm in enumerate(ALGORITHM_NAMES):
            bg = COLORS["panel"] if r % 2 == 0 else "#1f2430"
            ctk.CTkLabel(self, text=algorithm, anchor="w", height=34, fg_color=bg,
                         font=ctk.CTkFont(FONT_FAMILY, 13), text_color=COLORS["text"]).grid(
                row=3 + r, column=0, sticky="ew", padx=(14, 0), ipadx=14)
            for c, dist in enumerate(DISTRIBUTIONS, start=1):
                cell = ctk.CTkLabel(self, text="—", anchor="e", height=34, fg_color=bg,
                                    font=ctk.CTkFont(FONT_FAMILY, 13), text_color=COLORS["text"])
                if c == len(DISTRIBUTIONS):
                    cell.grid(row=3 + r, column=c, sticky="ew", padx=(0, 14), ipadx=14)
                else:
                    cell.grid(row=3 + r, column=c, sticky="ew", padx=0, ipadx=14)
                self._cells[(algorithm, dist)] = cell

        summary_row = 3 + len(ALGORITHM_NAMES)
        ctk.CTkLabel(self, text="FASTEST VS. SLOWEST BY DISTRIBUTION", anchor="w",
                     font=ctk.CTkFont(FONT_FAMILY, 11, "bold"), text_color=COLORS["muted"]).grid(
            row=summary_row, column=0, columnspan=4, sticky="ew", padx=18, pady=(16, 6))

        boxes = ctk.CTkFrame(self, fg_color="transparent")
        boxes.grid(row=summary_row + 1, column=0, columnspan=4, sticky="ew", padx=12, pady=(0, 16))
        self._extremes: dict[str, ctk.CTkLabel] = {}
        for i, dist in enumerate(DISTRIBUTIONS):
            boxes.grid_columnconfigure(i, weight=1, uniform="boxes")
            box = ctk.CTkFrame(boxes, fg_color=COLORS["panel_alt"], corner_radius=10)
            box.grid(row=0, column=i, sticky="nsew", padx=6)
            ctk.CTkLabel(box, text=dist, anchor="w", font=ctk.CTkFont(FONT_FAMILY, 13, "bold"),
                         text_color=COLORS["text"]).pack(fill="x", padx=12, pady=(10, 2))
            label = ctk.CTkLabel(box, text="—", anchor="w", justify="left",
                                 font=ctk.CTkFont(FONT_FAMILY, 12), text_color=COLORS["muted"])
            label.pack(fill="x", padx=12, pady=(0, 10))
            self._extremes[dist] = label

    def clear(self) -> None:
        for cell in self._cells.values():
            cell.configure(text="—", text_color=COLORS["text"])
        for label in self._extremes.values():
            label.configure(text="—")

    def update_results(self, result: ExperimentResult) -> None:
        table = result.median_table()
        status = result.summary.set_index(["algorithm", "distribution"])["status"]
        for dist in DISTRIBUTIONS:
            col = table[dist].dropna()
            fastest = col.idxmin() if not col.empty else None
            slowest = col.idxmax() if not col.empty else None
            for algorithm in ALGORITHM_NAMES:
                cell = self._cells[(algorithm, dist)]
                if status.get((algorithm, dist)) != "OK":
                    cell.configure(text="FAILED", text_color=COLORS["danger"])
                    continue
                color = (COLORS["success"] if algorithm == fastest
                         else COLORS["danger"] if algorithm == slowest
                         else COLORS["text"])
                cell.configure(text=format_ms(table.at[algorithm, dist]).removesuffix(" ms"),
                               text_color=color)

        extremes = result.extremes_per_distribution().set_index("distribution")
        for dist, label in self._extremes.items():
            if dist not in extremes.index:
                label.configure(text="No valid results")
                continue
            e = extremes.loc[dist]
            label.configure(
                text=(
                    f"Fastest:  {e['fastest']}  ({format_ms(e['fastest_ms'])})\n"
                    f"Slowest:  {e['slowest']}  ({format_ms(e['slowest_ms'])})\n"
                    f"Difference:  +{e['difference_pct']:,.0f}%  ({e['speedup']:,.1f}× slower)"
                )
            )
