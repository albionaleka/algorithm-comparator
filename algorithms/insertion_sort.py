"""Insertion Sort (standard implementation)."""

from __future__ import annotations


def insertion_sort(data: list[int]) -> list[int]:
    """Return a new list containing ``data`` sorted in ascending order.

    Builds the sorted list one element at a time: each new element ``key`` is
    shifted left past every larger element of the already-sorted prefix and
    inserted into its correct position. On sorted input no shifts happen,
    giving O(n) time; on reverse-sorted input every element shifts all the
    way to the front, giving O(n^2).

    The input list is never modified.
    """
    arr = list(data)
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0 and arr[j] > key:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = key
    return arr
