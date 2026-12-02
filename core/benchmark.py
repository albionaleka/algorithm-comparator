"""Benchmark engine: runs the five algorithms on the pre-generated datasets.

Designed to run in a background thread. It never touches the GUI; it reports
progress through a callback and can be cancelled between sorting calls with a
``threading.Event``.

Fairness and measurement rules
------------------------------
* Every run receives a fresh ``list`` copy of the stored dataset; the copy is
  made *before* the timer starts.
* Only the sorting call is timed with ``time.perf_counter()``; copying,
  verification, statistics, CSV writing, plotting and GUI updates are not.
* The garbage collector is paused for the duration of each timed call.
* The algorithm order is rotated on every repetition so no algorithm is
  always measured first or last.
* Every output is compared with the expected ascending result (the stored
  Sorted dataset, which contains exactly the same values). A combination with
  any incorrect output is marked FAILED and its timings are excluded.
"""

from __future__ import annotations

import gc
import platform
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from algorithms import ALGORITHM_NAMES, ALGORITHMS, SortFunction

from .dataset_generator import DISTRIBUTIONS, Datasets

REPETITIONS = 3
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_CSV = PROJECT_ROOT / "results" / "benchmark_results.csv"

# progress(done_runs, total_runs, algorithm, distribution, repetition)
ProgressCallback = Callable[[int, int, str, str, int], None]


class BenchmarkCancelled(Exception):
    """Raised when a running benchmark is cancelled."""


@dataclass
class ExperimentResult:
    """All measurements and statistics for one dataset size."""

    size: int
    repetitions: int
    summary: pd.DataFrame          # one row per (algorithm, distribution)
    raw: pd.DataFrame              # one row per timed run
    duration_s: float              # wall-clock time of the whole experiment
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    # ------------------------------------------------------------------ views

    def median_table(self) -> pd.DataFrame:
        """Algorithms × distributions table of median times (NaN where FAILED)."""
        ok = self.summary[self.summary["status"] == "OK"]
        table = ok.pivot(index="algorithm", columns="distribution", values="median_ms")
        return table.reindex(index=ALGORITHM_NAMES, columns=DISTRIBUTIONS)

    def failed(self) -> pd.DataFrame:
        return self.summary[self.summary["status"] != "OK"]

    def extremes_per_distribution(self) -> pd.DataFrame:
        """Fastest / slowest algorithm and their gap for each distribution."""
        table = self.median_table()
        rows = []
        for dist in DISTRIBUTIONS:
            col = table[dist].dropna()
            if col.empty:
                continue
            fast, slow = col.idxmin(), col.idxmax()
            fast_t, slow_t = float(col[fast]), float(col[slow])
            rows.append(
                {
                    "distribution": dist,
                    "fastest": fast,
                    "fastest_ms": fast_t,
                    "slowest": slow,
                    "slowest_ms": slow_t,
                    # How much more time the slowest needs, relative to the fastest.
                    "difference_pct": (slow_t - fast_t) / fast_t * 100.0 if fast_t > 0 else float("nan"),
                    "speedup": slow_t / fast_t if fast_t > 0 else float("nan"),
                }
            )
        return pd.DataFrame(rows)

    def overall_ranking(self) -> pd.Series:
        """Mean of each algorithm's three median times (lower is faster).

        Only algorithms that passed on every distribution are ranked.
        """
        return self.median_table().dropna().mean(axis=1).sort_values()

    def average_time_ms(self) -> float:
        """Average of all successful median times in this experiment."""
        return float(np.nanmean(self.median_table().to_numpy()))


# ---------------------------------------------------------------------- engine


def time_sort(func: SortFunction, data: list[int]) -> tuple[float, list[int]]:
    """Time a single sorting call; returns ``(milliseconds, result)``."""
    gc_was_enabled = gc.isenabled()
    gc.collect()
    gc.disable()
    try:
        start = time.perf_counter()
        result = func(data)
        end = time.perf_counter()
    finally:
        if gc_was_enabled:
            gc.enable()
    return (end - start) * 1000.0, result


def run_experiment(
    datasets: Datasets,
    size: int,
    repetitions: int = REPETITIONS,
    progress: ProgressCallback | None = None,
    cancel_event: threading.Event | None = None,
) -> ExperimentResult:
    """Benchmark all 5 algorithms × 3 distributions for one dataset size.

    Raises ``BenchmarkCancelled`` if ``cancel_event`` is set while running.
    """
    if size not in datasets:
        raise KeyError(f"No pre-generated datasets for size {size}")

    sets = datasets[size]
    expected = list(sets["Sorted"])  # same values as every dataset, ascending
    total = len(ALGORITHM_NAMES) * len(DISTRIBUTIONS) * repetitions
    done = 0
    raw_rows: list[dict] = []
    started = time.perf_counter()

    for distribution in DISTRIBUTIONS:
        original = sets[distribution]
        for rep in range(repetitions):
            shift = rep % len(ALGORITHM_NAMES)
            order = ALGORITHM_NAMES[shift:] + ALGORITHM_NAMES[:shift]
            for name in order:
                if cancel_event is not None and cancel_event.is_set():
                    raise BenchmarkCancelled()
                if progress:
                    progress(done, total, name, distribution, rep + 1)

                working_copy = list(original)                  # not timed
                elapsed_ms, result = time_sort(ALGORITHMS[name], working_copy)
                correct = result == expected                   # not timed

                raw_rows.append(
                    {
                        "size": size,
                        "algorithm": name,
                        "distribution": distribution,
                        "repetition": rep + 1,
                        "time_ms": elapsed_ms,
                        "correct": correct,
                    }
                )
                done += 1

    if progress:
        progress(total, total, "", "", repetitions)

    raw = pd.DataFrame(raw_rows)
    summary = summarize(raw)
    return ExperimentResult(
        size=size,
        repetitions=repetitions,
        summary=summary,
        raw=raw,
        duration_s=time.perf_counter() - started,
    )


def _worker_process_main(size: int, sets: dict, repetitions: int, out_queue) -> None:
    """Entry point of the isolated benchmark process (see ``run_experiment_isolated``)."""
    try:
        result = run_experiment(
            {size: sets}, size, repetitions,
            progress=lambda *args: out_queue.put(("progress", args)),
        )
        out_queue.put(("done", result))
    except Exception as exc:  # pragma: no cover - reported to the caller
        out_queue.put(("error", f"{type(exc).__name__}: {exc}"))


def run_experiment_isolated(
    datasets: Datasets,
    size: int,
    repetitions: int = REPETITIONS,
    progress: ProgressCallback | None = None,
    cancel_event: threading.Event | None = None,
    poll_interval: float = 0.05,
) -> ExperimentResult:
    """Run ``run_experiment`` in a separate process and wait for it.

    Meant to be called from the GUI's background thread. Pure-Python sorting
    holds the GIL, so running it in a thread of the GUI process makes it compete
    with the Tk event loop; that roughly doubled the measured times. A
    dedicated process keeps the measurements free of GUI overhead while the
    calling thread relays progress and keeps the interface responsive.

    The three pre-generated datasets for ``size`` are sent to the process
    unchanged (as copies), so every benchmark still uses exactly the same data.
    Setting ``cancel_event`` terminates the process immediately and raises
    ``BenchmarkCancelled``.
    """
    import multiprocessing as mp
    import queue as queue_mod

    ctx = mp.get_context("spawn")
    out_queue = ctx.Queue()
    sets = {name: tuple(values) for name, values in datasets[size].items()}
    process = ctx.Process(
        target=_worker_process_main, args=(size, sets, repetitions, out_queue), daemon=True
    )
    process.start()
    try:
        while True:
            if cancel_event is not None and cancel_event.is_set():
                raise BenchmarkCancelled()
            try:
                kind, payload = out_queue.get(timeout=poll_interval)
            except queue_mod.Empty:
                if not process.is_alive() and out_queue.empty():
                    raise RuntimeError(
                        f"Benchmark process exited unexpectedly (exit code {process.exitcode})."
                    )
                continue
            if kind == "progress":
                if progress:
                    progress(*payload)
            elif kind == "done":
                return payload
            else:
                raise RuntimeError(payload)
    finally:
        if process.is_alive():
            process.terminate()
        process.join(timeout=5)
        out_queue.close()


def summarize(raw: pd.DataFrame) -> pd.DataFrame:
    """Mean / median / min / max / standard deviation per combination (ms)."""
    rows = []
    for (size, algorithm, distribution), g in raw.groupby(
        ["size", "algorithm", "distribution"], sort=False
    ):
        t = g["time_ms"]
        ok = bool(g["correct"].all())
        stats = {
            "mean_ms": float(t.mean()),
            "median_ms": float(t.median()),
            "min_ms": float(t.min()),
            "max_ms": float(t.max()),
            "std_ms": float(t.std(ddof=1)) if len(t) > 1 else 0.0,
        }
        if not ok:  # never include timings of an incorrect algorithm
            stats = {k: float("nan") for k in stats}
        rows.append(
            {
                "size": int(size),
                "algorithm": algorithm,
                "distribution": distribution,
                "runs": int(len(t)),
                **stats,
                "correct": ok,
                "status": "OK" if ok else "FAILED",
            }
        )
    summary = pd.DataFrame(rows)
    summary["_a"] = summary["algorithm"].map(ALGORITHM_NAMES.index)
    summary["_d"] = summary["distribution"].map(DISTRIBUTIONS.index)
    return summary.sort_values(["_d", "_a"]).drop(columns=["_a", "_d"]).reset_index(drop=True)


def environment_info() -> dict[str, str]:
    return {
        "python": platform.python_version(),
        "os": f"{platform.system()} {platform.release()}",
        "machine": platform.machine(),
        "processor": platform.processor() or "unknown",
    }


def save_results(result: ExperimentResult, path: Path = RESULTS_CSV) -> Path:
    """Write the experiment's summary to CSV, replacing older rows for the same size.

    Results for other dataset sizes already in the file are kept, so the CSV
    accumulates the latest experiment for every size that has been run.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = result.summary.assign(repetitions=result.repetitions, timestamp=result.timestamp)
    if path.exists():
        try:
            old = pd.read_csv(path)
            old = old[old["size"] != result.size]
            new = pd.concat([old, new], ignore_index=True)
        except (pd.errors.ParserError, KeyError, pd.errors.EmptyDataError):
            pass  # unreadable / foreign file: overwrite it
    new = new.sort_values("size", kind="stable")
    new.to_csv(path, index=False, float_format="%.6f")
    return path
