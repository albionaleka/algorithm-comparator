"""Left sidebar: application title, dataset-size buttons, status and progress."""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from .theme import COLORS, FONT_FAMILY

STATUS_STYLES = {
    "ready": ("●  Ready", COLORS["muted"]),
    "running": ("●  Running benchmark…", COLORS["warning"]),
    "cancelling": ("●  Switching dataset size…", COLORS["warning"]),
    "completed": ("●  Completed", COLORS["success"]),
    "error": ("●  Error", COLORS["danger"]),
}


class Sidebar(ctk.CTkFrame):
    """Dataset-size selection plus live benchmark status."""

    def __init__(
        self,
        master,
        sizes: list[int],
        on_select: Callable[[int], None],
        dataset_note: str,
    ) -> None:
        super().__init__(master, corner_radius=0, fg_color=COLORS["sidebar"])
        self._on_select = on_select
        self._buttons: dict[int, ctk.CTkButton] = {}
        self._selected: int | None = None

        self.grid_columnconfigure(0, weight=1)
        pad = {"padx": 28}

        ctk.CTkLabel(
            self, text="Sorting Algorithm\nAnalyzer", justify="left", anchor="w",
            font=ctk.CTkFont(FONT_FAMILY, 26, "bold"), text_color=COLORS["text"],
        ).grid(row=0, column=0, sticky="ew", pady=(34, 6), **pad)
        ctk.CTkLabel(
            self, text="Compare sorting performance across different dataset configurations.",
            justify="left", anchor="w", wraplength=300,
            font=ctk.CTkFont(FONT_FAMILY, 13), text_color=COLORS["muted"],
        ).grid(row=1, column=0, sticky="ew", pady=(0, 28), **pad)

        self._section_label("DATASET SIZE").grid(row=2, column=0, sticky="ew", pady=(0, 10), **pad)

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=3, column=0, sticky="ew", **pad)
        buttons.grid_columnconfigure(0, weight=1)
        for i, size in enumerate(sizes):
            btn = ctk.CTkButton(
                buttons, text=f"{size:,} Elements", height=44, corner_radius=10, anchor="w",
                font=ctk.CTkFont(FONT_FAMILY, 14, "bold"),
                command=lambda s=size: self._on_select(s),
            )
            btn.grid(row=i, column=0, sticky="ew", pady=4)
            self._buttons[size] = btn
        self._refresh_buttons()

        self._section_label("BENCHMARK STATUS").grid(row=4, column=0, sticky="ew", pady=(30, 8), **pad)

        status = ctk.CTkFrame(self, fg_color=COLORS["panel"], corner_radius=12,
                              border_width=1, border_color=COLORS["border"])
        status.grid(row=5, column=0, sticky="ew", **pad)
        status.grid_columnconfigure(0, weight=1)
        self._status = ctk.CTkLabel(status, anchor="w", font=ctk.CTkFont(FONT_FAMILY, 14, "bold"))
        self._status.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 2))
        self._detail = ctk.CTkLabel(
            status, anchor="w", justify="left", wraplength=280,
            font=ctk.CTkFont(FONT_FAMILY, 12), text_color=COLORS["muted"],
        )
        self._detail.grid(row=1, column=0, sticky="ew", padx=16)
        self._progress = ctk.CTkProgressBar(
            status, height=8, corner_radius=4, progress_color=COLORS["accent"],
            fg_color=COLORS["panel_alt"],
        )
        self._progress.grid(row=2, column=0, sticky="ew", padx=16, pady=(12, 6))
        self._progress.set(0)
        self._progress_text = ctk.CTkLabel(
            status, anchor="w", font=ctk.CTkFont(FONT_FAMILY, 11), text_color=COLORS["muted"],
        )
        self._progress_text.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 12))

        self.grid_rowconfigure(6, weight=1)  # push the footer down
        ctk.CTkLabel(
            self, text=dataset_note, justify="left", anchor="w", wraplength=300,
            font=ctk.CTkFont(FONT_FAMILY, 11), text_color=COLORS["muted"],
        ).grid(row=7, column=0, sticky="ew", pady=(10, 24), **pad)

        self.set_status("ready", "Click a dataset size to benchmark all five algorithms.")

    # ------------------------------------------------------------------ helpers

    def _section_label(self, text: str) -> ctk.CTkLabel:
        return ctk.CTkLabel(self, text=text, anchor="w", text_color=COLORS["muted"],
                            font=ctk.CTkFont(FONT_FAMILY, 11, "bold"))

    def _refresh_buttons(self) -> None:
        for size, btn in self._buttons.items():
            if size == self._selected:
                btn.configure(fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
                              text_color="#ffffff", border_width=0,
                              text=f"▶  {size:,} Elements")
            else:
                btn.configure(fg_color=COLORS["panel_alt"], hover_color=COLORS["border"],
                              text_color=COLORS["text"], border_width=1,
                              border_color=COLORS["border"], text=f"     {size:,} Elements")

    # ------------------------------------------------------------------ public API

    def set_selected(self, size: int | None) -> None:
        self._selected = size
        self._refresh_buttons()

    def set_status(self, state: str, detail: str = "") -> None:
        text, color = STATUS_STYLES[state]
        self._status.configure(text=text, text_color=color)
        self._detail.configure(text=detail)
        if state != "running":
            self._progress_text.configure(text="")
        if state in ("ready", "error"):
            self._progress.set(0)
        if state == "completed":
            self._progress.set(1)

    def set_progress(self, fraction: float, text: str) -> None:
        self._progress.set(max(0.0, min(1.0, fraction)))
        self._progress_text.configure(text=text)
