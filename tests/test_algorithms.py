"""Correctness tests for the algorithms, datasets and benchmark engine.

Run with:  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import random
import sys
import tempfile
import threading
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402

from algorithms import ALGORITHM_NAMES, ALGORITHMS  # noqa: E402
from core import (  # noqa: E402
    DATASET_SIZES,
    DISTRIBUTIONS,
    BenchmarkCancelled,
    generate_datasets,
    run_experiment,
    save_results,
)


def assert_sorted_permutation(test, original, result) -> None:
    test.assertEqual(len(result), len(original))
    for a, b in zip(result, result[1:]):
        test.assertLessEqual(a, b)
    test.assertEqual(Counter(result), Counter(original))


class TestAlgorithms(unittest.TestCase):
    CASES = {
        "empty": [],
        "single": [7],
        "two": [2, 1],
        "random": random.Random(1).sample(range(-10_000, 10_000), 400),
        "duplicates": [5, 3, 5, 1, 3, 3, 9, 1, 5, 0, 0, 9],
        "all equal": [4] * 60,
        "negative and positive": [-3, 10, -50, 0, 7, -1, 22, -22, 3, 0],
        "sorted": list(range(-100, 200)),
        "reverse": list(range(300, -50, -1)),
    }

    def test_cases(self) -> None:
        for name, func in ALGORITHMS.items():
            for case, data in self.CASES.items():
                with self.subTest(algorithm=name, case=case):
                    assert_sorted_permutation(self, data, func(data))

    def test_input_not_modified_and_tuple_input(self) -> None:
        data = [9, 2, 7, 2, -4, 0, 5]
        for name, func in ALGORITHMS.items():
            with self.subTest(algorithm=name):
                result = func(data)
                self.assertEqual(data, [9, 2, 7, 2, -4, 0, 5])
                self.assertEqual(func(tuple(data)), result)
                self.assertIsInstance(result, list)

    def test_all_algorithms_agree(self) -> None:
        rng = random.Random(3)
        for _ in range(20):
            data = [rng.randint(-500, 500) for _ in range(rng.randint(0, 300))]
            outputs = [func(data) for func in ALGORITHMS.values()]
            for name, out in zip(ALGORITHM_NAMES, outputs):
                with self.subTest(algorithm=name):
                    self.assertEqual(out, outputs[0])

    def test_quick_sort_large_ordered_inputs(self) -> None:
        func = ALGORITHMS["Quick Sort"]
        for data in (list(range(20_000)), list(range(20_000, 0, -1)), [1] * 20_000):
            assert_sorted_permutation(self, data, func(data))


class TestDatasets(unittest.TestCase):
    def setUp(self) -> None:
        self.datasets = generate_datasets()

    def test_fifteen_datasets(self) -> None:
        self.assertEqual(list(self.datasets), DATASET_SIZES)
        for size in DATASET_SIZES:
            self.assertEqual(list(self.datasets[size]), DISTRIBUTIONS)
            for dist in DISTRIBUTIONS:
                self.assertEqual(len(self.datasets[size][dist]), size)

    def test_derived_from_same_values(self) -> None:
        for size in DATASET_SIZES:
            sets = self.datasets[size]
            self.assertEqual(Counter(sets["Random"]), Counter(sets["Sorted"]))
            self.assertEqual(list(sets["Reverse Sorted"]), list(sets["Sorted"])[::-1])
            s = sets["Sorted"]
            self.assertTrue(all(a <= b for a, b in zip(s, s[1:])))

    def test_reproducible_and_immutable(self) -> None:
        again = generate_datasets()
        self.assertEqual(self.datasets[1000]["Random"], again[1000]["Random"])
        self.assertIsInstance(self.datasets[500]["Random"], tuple)
        with self.assertRaises(TypeError):
            self.datasets[500]["Random"] = ()  # type: ignore[index]


class TestBenchmark(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.datasets = generate_datasets(sizes=[60, 120])

    def test_experiment(self) -> None:
        before = {d: self.datasets[60][d] for d in DISTRIBUTIONS}
        result = run_experiment(self.datasets, 60, repetitions=3)
        self.assertEqual(len(result.raw), 5 * 3 * 3)
        self.assertEqual(len(result.summary), 15)
        self.assertTrue((result.summary["status"] == "OK").all())
        s = result.summary
        self.assertTrue((s["min_ms"] <= s["median_ms"]).all())
        self.assertTrue((s["median_ms"] <= s["max_ms"]).all())
        self.assertEqual(result.median_table().shape, (5, 3))
        self.assertEqual(len(result.extremes_per_distribution()), 3)
        self.assertEqual({d: self.datasets[60][d] for d in DISTRIBUTIONS}, before)

    def test_failed_algorithm_is_excluded(self) -> None:
        import algorithms

        original = algorithms.ALGORITHMS["Bubble Sort"]
        import core.benchmark as bench

        bench.ALGORITHMS["Bubble Sort"] = lambda data: list(data)  # deliberately wrong
        try:
            result = run_experiment(self.datasets, 60, repetitions=2)
        finally:
            bench.ALGORITHMS["Bubble Sort"] = original
        bubble = result.summary[result.summary["algorithm"] == "Bubble Sort"]
        random_row = bubble[bubble["distribution"] == "Random"].iloc[0]
        self.assertEqual(random_row["status"], "FAILED")
        self.assertTrue(pd.isna(random_row["median_ms"]))
        self.assertTrue(pd.isna(result.median_table().at["Bubble Sort", "Random"]))
        self.assertNotIn("Bubble Sort", result.overall_ranking().index)

    def test_cancel(self) -> None:
        event = threading.Event()
        event.set()
        with self.assertRaises(BenchmarkCancelled):
            run_experiment(self.datasets, 60, cancel_event=event)

    def test_save_results_upserts_by_size(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.csv"
            save_results(run_experiment(self.datasets, 60, repetitions=1), path)
            save_results(run_experiment(self.datasets, 120, repetitions=1), path)
            save_results(run_experiment(self.datasets, 60, repetitions=1), path)
            df = pd.read_csv(path)
            self.assertEqual(sorted(df["size"].unique()), [60, 120])
            self.assertEqual(len(df), 30)


if __name__ == "__main__":
    unittest.main()
