"""Sorting Algorithm Performance Analyzer — desktop application entry point.

Run with:  python main.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Make the project packages importable no matter where the script is started from.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gui.main_window import App  # noqa: E402


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
