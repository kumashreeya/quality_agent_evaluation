"""Binary search implementation.

Well-documented search algorithms.
"""

from typing import Optional


def binary_search(items: list[int], target: int) -> Optional[int]:
    """Find target in sorted list using binary search.

    Args:
        items: Sorted list of integers.
        target: Value to find.

    Returns:
        Index of target, or None if not found.
    """
    low = 0
    high = len(items) - 1

    while low <= high:
        mid = (low + high) // 2
        if items[mid] == target:
            return mid
        elif items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1

    return None


def linear_search(items: list, target) -> Optional[int]:
    """Find target using linear search.

    Args:
        items: List to search.
        target: Value to find.

    Returns:
        Index of target, or None if not found.
    """
    for i, item in enumerate(items):
        if item == target:
            return i
    return None


def find_min(items: list[int]) -> Optional[int]:
    """Find minimum value.

    Args:
        items: List of integers.

    Returns:
        Minimum value, or None if empty.
    """
    if not items:
        return None
    result = items[0]
    for item in items[1:]:
        if item < result:
            result = item
    return result


def find_max(items: list[int]) -> Optional[int]:
    """Find maximum value.

    Args:
        items: List of integers.

    Returns:
        Maximum value, or None if empty.
    """
    if not items:
        return None
    result = items[0]
    for item in items[1:]:
        if item > result:
            result = item
    return result
