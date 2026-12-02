"""Shared colours and fonts for the dark theme (used by the GUI and the charts)."""

from __future__ import annotations

COLORS: dict[str, str] = {
    "bg": "#111318",          # window background
    "sidebar": "#171a21",     # sidebar surface
    "panel": "#1c2029",       # cards, chart and table surface
    "panel_alt": "#222733",   # alternating table rows, idle buttons
    "border": "#2d3340",
    "grid": "#2a2f3b",
    "text": "#e8eaed",
    "muted": "#9aa3b2",
    "accent": "#338ced",      # selected size button, progress bar
    "accent_hover": "#2a78cf",
    "bar": "#56627a",         # default bar colour
    "success": "#1fbf5a",     # fastest / completed
    "warning": "#e3a008",     # running
    "danger": "#ef5b5b",      # slowest / failed
}

FONT_FAMILY = "Segoe UI"
