"""Pre-generation of all benchmark datasets.

At application start-up, 15 datasets are created once and kept in memory:
for each of the five sizes, one Random dataset plus a Sorted and a
Reverse-Sorted dataset derived from *the same values*. Benchmarks only ever
read these lists and hand copies to the algorithms.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Mapping

import numpy as np

DATASET_SIZES: list[int] = [500, 1000, 2000, 5000, 10000]
DISTRIBUTIONS: list[str] = ["Random", "Sorted", "Reverse Sorted"]

DEFAULT_SEED = 42
VALUE_LOW = -100_000  # includes negative numbers
VALUE_HIGH = 100_000

Datasets = Mapping[int, Mapping[str, tuple[int, ...]]]


def generate_datasets(
    sizes: list[int] = DATASET_SIZES,
    seed: int = DEFAULT_SEED,
    low: int = VALUE_LOW,
    high: int = VALUE_HIGH,
) -> Datasets:
    """Generate every dataset once.

    For each size the Random dataset is drawn first (NumPy, fixed seed); the
    Sorted and Reverse-Sorted datasets contain exactly the same values in
    ascending / descending order. (Ordering the generated data uses NumPy and is
    part of dataset preparation only — it is never benchmarked.)

    Datasets are stored as tuples inside read-only mappings, so no algorithm or
    benchmark step can modify an original dataset by accident.
    """
    rng = np.random.default_rng(seed)
    datasets: dict[int, Mapping[str, tuple[int, ...]]] = {}
    for size in sizes:
        values = rng.integers(low, high, size=size, endpoint=True)
        ascending = np.sort(values, kind="stable")
        datasets[size] = MappingProxyType(
            {
                "Random": tuple(values.tolist()),
                "Sorted": tuple(ascending.tolist()),
                "Reverse Sorted": tuple(ascending[::-1].tolist()),
            }
        )
    return MappingProxyType(datasets)
