"""Selection Sort (standard minimum-element selection)."""

from __future__ import annotations


def selection_sort(data: list[int]) -> list[int]:
    """Return a new list containing ``data`` sorted in ascending order.

    For each position ``i`` the algorithm scans the unsorted suffix
    ``arr[i:]`` for its minimum element and swaps it into position ``i``.
    It always performs n(n-1)/2 comparisons, regardless of input order.

    The input list is never modified.
    """
    arr = list(data)
    n = len(arr)
    for i in range(n - 1):
        min_index = i
        for j in range(i + 1, n):
            if arr[j] < arr[min_index]:
                min_index = j
        if min_index != i:
            arr[i], arr[min_index] = arr[min_index], arr[i]
    return arr
