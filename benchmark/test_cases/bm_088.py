"""List utility functions.

Provides well-documented list operations.
"""

from typing import TypeVar, Optional

T = TypeVar("T")


def flatten(nested: list[list[T]]) -> list[T]:
    """Flatten a list of lists into a single list.

    Args:
        nested: List of lists.

    Returns:
        Flattened list.
    """
    return [item for sublist in nested for item in sublist]


def unique(items: list[T]) -> list[T]:
    """Remove duplicates preserving order.

    Args:
        items: Input list.

    Returns:
        List with duplicates removed.
    """
    return list(dict.fromkeys(items))


def chunk(items: list[T], size: int) -> list[list[T]]:
    """Split list into chunks of given size.

    Args:
        items: Input list.
        size: Chunk size.

    Returns:
        List of chunks.
    """
    return [items[i:i + size] for i in range(0, len(items), size)]


def find_first(items: list[T], predicate) -> Optional[T]:
    """Find first item matching predicate.

    Args:
        items: Input list.
        predicate: Function returning bool.

    Returns:
        First matching item or None.
    """
    for item in items:
        if predicate(item):
            return item
    return None
