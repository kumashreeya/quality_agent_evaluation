"""Stack and Queue implementations.

Well-documented data structure implementations.
"""

from typing import TypeVar, Optional

T = TypeVar("T")


class Stack:
    """Last-in, first-out stack."""

    def __init__(self) -> None:
        """Initialize empty stack."""
        self._items: list = []

    def push(self, item: T) -> None:
        """Push item onto stack.

        Args:
            item: Item to push.
        """
        self._items.append(item)

    def pop(self) -> Optional[T]:
        """Pop top item from stack.

        Returns:
            Top item, or None if empty.
        """
        if not self._items:
            return None
        return self._items.pop()

    def peek(self) -> Optional[T]:
        """View top item without removing.

        Returns:
            Top item, or None if empty.
        """
        if not self._items:
            return None
        return self._items[-1]

    def is_empty(self) -> bool:
        """Check if stack is empty.

        Returns:
            True if empty.
        """
        return len(self._items) == 0

    def size(self) -> int:
        """Get stack size.

        Returns:
            Number of items.
        """
        return len(self._items)


class Queue:
    """First-in, first-out queue."""

    def __init__(self) -> None:
        """Initialize empty queue."""
        self._items: list = []

    def enqueue(self, item: T) -> None:
        """Add item to end of queue.

        Args:
            item: Item to add.
        """
        self._items.append(item)

    def dequeue(self) -> Optional[T]:
        """Remove and return front item.

        Returns:
            Front item, or None if empty.
        """
        if not self._items:
            return None
        return self._items.pop(0)

    def is_empty(self) -> bool:
        """Check if queue is empty.

        Returns:
            True if empty.
        """
        return len(self._items) == 0
