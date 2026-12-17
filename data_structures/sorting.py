"""Sorting and shuffling algorithms.

merge_sort           : O(n log n), stable - sort the library by title / artist / plays
fisher_yates_shuffle : O(n), every order equally likely - shuffle mode
"""
import random


def merge_sort(items, key=lambda x: x, reverse=False):
    items = list(items)
    if len(items) <= 1:
        return items
    mid = len(items) // 2
    left = merge_sort(items[:mid], key, reverse)
    right = merge_sort(items[mid:], key, reverse)
    return _merge(left, right, key, reverse)


def _merge(left, right, key, reverse):
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        a, b = key(left[i]), key(right[j])
        # take from the left on ties, which keeps the sort stable
        take_left = (a >= b) if reverse else (a <= b)
        if take_left:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


def fisher_yates_shuffle(items, rng=None):
    """Shuffle the list in place and return it."""
    rng = rng or random
    for i in range(len(items) - 1, 0, -1):
        j = rng.randint(0, i)
        items[i], items[j] = items[j], items[i]
    return items
