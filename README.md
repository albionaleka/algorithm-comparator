# Sorting Algorithm Performance Analyzer (Desktop)

A dark-themed desktop application, built with **CustomTkinter** and embedded **Matplotlib**
charts. It benchmarks five manually implemented sorting algorithms (Bubble, Selection,
Insertion, Merge and Quick Sort) on Random, Sorted and Reverse-Sorted datasets.

## Installation

Requires **Python 3.12+** (with Tkinter, which the standard Windows/macOS installers include).

```powershell
cd sorting-analyzer
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Running

```powershell
python main.py
```

1. On start-up, all **15 datasets** (5 sizes × 3 distributions) are generated once and
   kept in memory.
2. Click a size in the sidebar (**500, 1,000, 2,000, 5,000 or 10,000 Elements**). The
   benchmark starts immediately; there is no separate Run button.
3. The sidebar shows the current algorithm, dataset, repetition, progress bar and elapsed
   time. The window stays responsive throughout.
4. When the run finishes, the statistic cards, the three charts and the comparison table are
   updated, and the results are written to `results/benchmark_results.csv`.
5. Click another size at any time. A run that is still in progress is stopped and replaced.

Expect roughly 5 s for 1,000 elements and a few minutes for 10,000 elements. The
O(n²) algorithms dominate the time, and none of them is skipped.

## How the benchmark works

| Step | Implementation |
|---|---|
| Datasets | NumPy `default_rng(42)`. The Random dataset is drawn first, values in [−100,000, 100,000]. Sorted and Reverse-Sorted hold **the same values** in ascending / descending order. Stored as read-only tuples. |
| Runs | 5 algorithms × 3 distributions × **3 repetitions** = 45 timed runs per size. The algorithm order rotates on each repetition. |
| Timing | `time.perf_counter()` around the sort call only. Each run gets a fresh `list` copy made **before** the timer starts. The garbage collector is paused during the call. |
| Statistics | Mean, median, min, max and sample standard deviation (ms). The **median** is the primary comparison. |
| Correctness | Each output is compared with the expected ascending result. Any incorrect output marks that combination **FAILED**, and its timings are excluded from the cards, charts and table. |
| Isolation | The GUI's background thread runs the sorting in a separate worker process and relays its progress. Pure-Python sorting holds the GIL, so running it in a thread of the GUI process made it compete with the Tk event loop, which roughly doubled the measured times. The worker process receives copies of the same pre-generated datasets. |

## Interface

- **Sidebar (≈30%)**: title, description, the five dataset-size buttons (the active one is
  highlighted in blue), benchmark status, current step, progress bar and elapsed time.
- **Main area (≈70%, scrollable)**:
  - **Header**: dataset size, status badge and an experiment summary.
  - **Four statistic cards**: Dataset Size; Fastest and Slowest Algorithm (by the average of
    each algorithm's three medians); Average Execution Time (the mean of the 15 medians).
  - **Three embedded charts** (`FigureCanvasTkAgg`): Random (top-left), Sorted (top-right)
    and Reverse-Sorted (bottom, full width). The fastest bar is green with a ★, and every bar
    shows its median time. The y-axis switches to a log scale when times differ by more than
    20×.
  - **Comparison table**: median times per algorithm and distribution (fastest in green,
    slowest in red), plus the fastest, slowest and percentage difference for each
    distribution.

## Tests

```powershell
python -m unittest discover -s tests -v
```

The tests cover empty, single-element, duplicate, negative, sorted and reverse-sorted
inputs; agreement between all five algorithms; input immutability; dataset generation
(15 datasets, the same values, reproducible, read-only); exclusion of failed results;
cancellation; and CSV export.

## Project structure

```text
sorting-analyzer/
├── algorithms/            # bubble, selection, insertion, merge, quick (randomized pivot)
├── core/
│   ├── dataset_generator.py   # 15 datasets generated once at start-up
│   └── benchmark.py           # timing, statistics, verification, worker process, CSV
├── gui/
│   ├── main_window.py     # window layout, background thread, progress queue
│   ├── sidebar.py         # size buttons, status, progress bar
│   ├── dashboard.py       # header, cards, embedded charts, table
│   ├── statistics.py      # StatCard and ResultsTable widgets
│   └── theme.py           # dark colour palette
├── visualization/
│   └── matplotlib_charts.py
├── results/
│   └── benchmark_results.csv  # latest result for every size you have run
├── tests/
├── main.py
├── requirements.txt
└── README.md
```

## Notes

- Timings measure these pure-Python implementations on your machine, including
  interpreter overhead. Close CPU-heavy programs for more stable numbers.
- Quick Sort uses a seeded `random.Random` for its pivots, so runs are reproducible.
