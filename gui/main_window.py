"""Application window: wires the sidebar, dashboard and background benchmark thread.

Threading model
---------------
Benchmarks run in a daemon worker thread. The worker never touches Tk widgets;
the sorting itself runs in a separate process (``run_experiment_isolated``) so it
never competes with the Tk event loop for the GIL. The thread puts messages on a
``queue.Queue`` that the Tk main loop drains every
``POLL_MS`` milliseconds with ``after()``. Clicking another dataset size while a
benchmark is running stops it immediately and starts the new
one as soon as the worker has stopped.
"""

from __future__ import annotations

import queue
import threading
import time
import traceback

import customtkinter as ctk

from algorithms import ALGORITHM_NAMES
from core import (
    DATASET_SIZES,
    DISTRIBUTIONS,
    REPETITIONS,
    RESULTS_CSV,
    BenchmarkCancelled,
    generate_datasets,
    run_experiment_isolated,
    save_results,
)
from core.dataset_generator import DEFAULT_SEED

from .dashboard import Dashboard
from .sidebar import Sidebar
from .theme import COLORS

POLL_MS = 100
TOTAL_RUNS = len(ALGORITHM_NAMES) * len(DISTRIBUTIONS) * REPETITIONS


class App(ctk.CTk):
    def __init__(self) -> None:
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        super().__init__(fg_color=COLORS["bg"])

        self.title("Sorting Algorithm Performance Analyzer")
        self.geometry("1400x850")
        self.minsize(1100, 700)

        # All 15 datasets are generated once, up front, and kept for the app's lifetime.
        self.datasets = generate_datasets()

        self._queue: queue.Queue = queue.Queue()
        self._worker: threading.Thread | None = None
        self._cancel_event: threading.Event | None = None
        self._running_size: int | None = None
        self._pending_size: int | None = None
        self._started_at = 0.0
        self._last_progress: tuple | None = None
        self._last_distribution: str | None = None

        # ≈30% / 70% split.
        self.grid_columnconfigure(0, weight=3, uniform="split")
        self.grid_columnconfigure(1, weight=7, uniform="split")
        self.grid_rowconfigure(0, weight=1)

        note = (
            f"{len(DATASET_SIZES) * len(DISTRIBUTIONS)} datasets pre-generated at start-up "
            f"(NumPy, seed {DEFAULT_SEED}). Each benchmark: {TOTAL_RUNS} timed runs, "
            f"median of {REPETITIONS} repetitions."
        )
        self.sidebar = Sidebar(self, DATASET_SIZES, self.select_size, note)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        scaling = ctk.ScalingTracker.get_window_scaling(self)
        self.dashboard = Dashboard(self, scaling=scaling)
        self.dashboard.grid(row=0, column=1, sticky="nsew")

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(POLL_MS, self._poll)

    # ------------------------------------------------------------------ actions

    def select_size(self, size: int) -> None:
        """Sidebar callback: benchmark ``size`` right away (no extra Run button)."""
        if self._worker is not None and self._worker.is_alive():
            if size == self._running_size and self._pending_size is None:
                return  # already running this size
            self._pending_size = size
            self.sidebar.set_selected(size)
            if self._cancel_event is not None:
                self._cancel_event.set()
            self.sidebar.set_status(
                "cancelling",
                f"Stopping the {self._running_size:,}-element run, "
                f"then starting {size:,} elements.",
            )
            return
        self._start(size)

    def _start(self, size: int) -> None:
        self._pending_size = None
        self._running_size = size
        self._cancel_event = threading.Event()
        self._started_at = time.perf_counter()
        self._last_progress = None
        self._last_distribution = None

        self.sidebar.set_selected(size)
        self.sidebar.set_status("running", "Starting the benchmark process…")
        self.sidebar.set_progress(0, f"0 / {TOTAL_RUNS} runs")
        self.dashboard.show_running(size, TOTAL_RUNS)

        self._worker = threading.Thread(
            target=self._work, args=(size, self._cancel_event), daemon=True
        )
        self._worker.start()

    # ------------------------------------------------------------------ worker thread

    def _work(self, size: int, cancel_event: threading.Event) -> None:
        def progress(done: int, total: int, algorithm: str, distribution: str, rep: int) -> None:
            self._queue.put(("progress", size, done, total, algorithm, distribution, rep))

        try:
            result = run_experiment_isolated(
                self.datasets, size, REPETITIONS, progress, cancel_event
            )
            path = save_results(result)
            self._queue.put(("done", size, result, path))
        except BenchmarkCancelled:
            self._queue.put(("cancelled", size))
        except Exception as exc:  # report any unexpected error in the GUI
            traceback.print_exc()
            self._queue.put(("error", size, f"{type(exc).__name__}: {exc}"))

    # ------------------------------------------------------------------ main-thread polling

    def _poll(self) -> None:
        try:
            while True:
                message = self._queue.get_nowait()
                kind = message[0]
                if kind == "progress":
                    self._last_progress = message  # coalesce: only the latest matters
                elif kind == "done":
                    self._finish_done(*message[1:])
                elif kind == "cancelled":
                    self._finish_cancelled()
                elif kind == "error":
                    self._finish_error(message[1], message[2])
        except queue.Empty:
            pass

        if self._worker is not None and self._worker.is_alive() and self._pending_size is None:
            self._render_progress()

        self.after(POLL_MS, self._poll)

    def _render_progress(self) -> None:
        elapsed = time.perf_counter() - self._started_at
        if self._last_progress is None:
            self.sidebar.set_progress(0, f"0 / {TOTAL_RUNS} runs · {elapsed:.1f} s")
            return
        _, size, done, total, algorithm, distribution, rep = self._last_progress
        self.sidebar.set_progress(done / total, f"{done} / {total} runs · {elapsed:.1f} s elapsed")
        if algorithm:
            self.sidebar.set_status(
                "running",
                f"{algorithm}\n{distribution} dataset · {size:,} elements · "
                f"repetition {rep} of {REPETITIONS}",
            )
            if distribution != self._last_distribution:  # redraw the chart area sparingly
                self._last_distribution = distribution
                self.dashboard.show_progress(algorithm, distribution, rep)

    def _finish_done(self, size: int, result, path) -> None:
        self._worker = None
        if self._pending_size is not None:  # user already picked another size
            self._start(self._pending_size)
            return
        self.sidebar.set_status(
            "completed",
            f"{size:,} elements · {len(result.raw)} runs in {result.duration_s:.1f} s.",
        )
        self.dashboard.show_result(result, f"results/{RESULTS_CSV.name}")

    def _finish_cancelled(self) -> None:
        self._worker = None
        if self._pending_size is not None:
            self._start(self._pending_size)
        else:
            self.sidebar.set_status("ready", "Benchmark cancelled.")

    def _finish_error(self, size: int, message: str) -> None:
        self._worker = None
        self.sidebar.set_status("error", message)
        self.dashboard.show_error(message)
        if self._pending_size is not None:
            self._start(self._pending_size)

    def _on_close(self) -> None:
        if self._cancel_event is not None:
            self._cancel_event.set()
        self.quit()
        self.destroy()
