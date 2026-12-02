"""Bubble Sort (optimized with early termination)."""

from __future__ import annotations


def bubble_sort(data: list[int]) -> list[int]:
    """Return a new list containing ``data`` sorted in ascending order.

    Repeatedly steps through the list, swapping adjacent out-of-order pairs.
    After each pass the largest remaining element has "bubbled" to the end,
    so the scanned region shrinks by one. If a full pass performs no swaps the
    list is already sorted and the algorithm stops early, giving O(n) time on
    sorted input.

    The input list is never modified.
    """
    arr = list(data)
    n = len(arr)
    end = n - 1
    while end > 0:
        swapped = False
        last_swap = 0
        for i in range(end):
            if arr[i] > arr[i + 1]:
                arr[i], arr[i + 1] = arr[i + 1], arr[i]
                swapped = True
                last_swap = i
        if not swapped:
            break  # early termination: no swaps means the list is sorted
        # Everything after the last swap is already in its final position.
        end = last_swap
    return arr
