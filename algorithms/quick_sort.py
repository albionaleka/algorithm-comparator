"""Quick Sort (randomized pivot, Hoare partition scheme)."""

from __future__ import annotations

import random

# A dedicated, seeded generator keeps pivot choices reproducible between runs
# without touching Python's global random state.
_pivot_rng = random.Random(2024)


def _randomized_partition(arr: list[int], lo: int, hi: int) -> int:
    """Partition ``arr[lo..hi]`` around a randomly chosen pivot.

    The randomly chosen element is swapped to the front and used as the pivot
    value for Hoare's partition scheme. Random pivots make the O(n^2) worst
    case vanishingly unlikely for any fixed input order (sorted,
    reverse-sorted, ...), and Hoare's scheme copes well with duplicates.

    Returns an index ``p`` such that every element of ``arr[lo..p]`` is
    <= every element of ``arr[p+1..hi]``.
    """
    r = _pivot_rng.randint(lo, hi)
    arr[lo], arr[r] = arr[r], arr[lo]
    pivot = arr[lo]

    i = lo - 1
    j = hi + 1
    while True:
        i += 1
        while arr[i] < pivot:
            i += 1
        j -= 1
        while arr[j] > pivot:
            j -= 1
        if i >= j:
            return j
        arr[i], arr[j] = arr[j], arr[i]


def _quick_sort(arr: list[int], lo: int, hi: int) -> None:
    # Recurse into the smaller partition and loop on the larger one, which
    # bounds the recursion depth (stack space) to O(log n).
    while lo < hi:
        p = _randomized_partition(arr, lo, hi)
        if p - lo < hi - p:
            _quick_sort(arr, lo, p)
            lo = p + 1
        else:
            _quick_sort(arr, p + 1, hi)
            hi = p


def quick_sort(data: list[int]) -> list[int]:
    """Return a new list containing ``data`` sorted in ascending order.

    Picks a random pivot, partitions the list so smaller elements come before
    larger ones, and recursively sorts both partitions. Expected time is
    O(n log n) for every input order; the O(n^2) worst case requires
    consistently unlucky pivot choices.

    The input list is never modified (the sort works in place on a copy).
    """
    arr = list(data)
    _quick_sort(arr, 0, len(arr) - 1)
    return arr
