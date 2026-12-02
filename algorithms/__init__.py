"""The five manually implemented sorting algorithms.

Every function takes a list of integers and returns a *new* ascending list;
the input list is never modified.
"""

from __future__ import annotations

from typing import Callable

from .bubble_sort import bubble_sort
from .insertion_sort import insertion_sort
from .merge_sort import merge_sort
from .quick_sort import quick_sort
from .selection_sort import selection_sort

SortFunction = Callable[[list[int]], list[int]]

ALGORITHMS: dict[str, SortFunction] = {
    "Bubble Sort": bubble_sort,
    "Selection Sort": selection_sort,
    "Insertion Sort": insertion_sort,
    "Merge Sort": merge_sort,
    "Quick Sort": quick_sort,
}

ALGORITHM_NAMES: list[str] = list(ALGORITHMS)

__all__ = [
    "ALGORITHMS",
    "ALGORITHM_NAMES",
    "SortFunction",
    "bubble_sort",
    "insertion_sort",
    "merge_sort",
    "quick_sort",
    "selection_sort",
]
