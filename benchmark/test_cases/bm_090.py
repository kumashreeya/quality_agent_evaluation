"""Sorting algorithms.

Well-documented implementations of common sorting algorithms.
"""


def bubble_sort(items: list[int]) -> list[int]:
    """Sort using bubble sort.

    Args:
        items: List to sort.

    Returns:
        Sorted list.
    """
    result = list(items)
    n = len(result)
    for i in range(n):
        for j in range(0, n - i - 1):
            if result[j] > result[j + 1]:
                result[j], result[j + 1] = result[j + 1], result[j]
    return result


def insertion_sort(items: list[int]) -> list[int]:
    """Sort using insertion sort.

    Args:
        items: List to sort.

    Returns:
        Sorted list.
    """
    result = list(items)
    for i in range(1, len(result)):
        key = result[i]
        j = i - 1
        while j >= 0 and result[j] > key:
            result[j + 1] = result[j]
            j -= 1
        result[j + 1] = key
    return result


def merge_sort(items: list[int]) -> list[int]:
    """Sort using merge sort.

    Args:
        items: List to sort.

    Returns:
        Sorted list.
    """
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid])
    right = merge_sort(items[mid:])
    return _merge(left, right)


def _merge(left: list[int], right: list[int]) -> list[int]:
    """Merge two sorted lists.

    Args:
        left: First sorted list.
        right: Second sorted list.

    Returns:
        Merged sorted list.
    """
    result: list[int] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result
