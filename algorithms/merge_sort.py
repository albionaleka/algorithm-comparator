"""Merge Sort (recursive, top-down divide and conquer)."""

from __future__ import annotations


def _merge(left: list[int], right: list[int]) -> list[int]:
    """Merge two sorted lists into one sorted list (stable)."""
    merged: list[int] = []
    i = j = 0
    len_left, len_right = len(left), len(right)
    while i < len_left and j < len_right:
        # "<=" keeps equal elements in their original order -> stable.
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    if i < len_left:
        merged.extend(left[i:])
    if j < len_right:
        merged.extend(right[j:])
    return merged


def _merge_sort(arr: list[int]) -> list[int]:
    if len(arr) <= 1:
        return arr
    mid = len(arr) // 2
    return _merge(_merge_sort(arr[:mid]), _merge_sort(arr[mid:]))


def merge_sort(data: list[int]) -> list[int]:
    """Return a new list containing ``data`` sorted in ascending order.

    Recursively splits the list into halves until each part has at most one
    element, then merges the sorted halves back together. The recursion is
    O(log n) deep and every level does O(n) merging work, so the running time
    is O(n log n) for every input arrangement. Merging needs O(n) extra space.

    The input list is never modified.
    """
    return _merge_sort(list(data))
