#!/usr/bin/env python3
"""
Run from quality_agent/:  python create_batch_6.py
Creates files bm_086.py through bm_100.py in benchmark/test_cases/
Also creates bm_093/ subfolder with requirements.txt for M14 testing,
and bm_094/ and bm_095/ subfolders for additional M14 files.
Files 96-100 have intentional syntax errors for M16 testing.
"""
import os
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmark", "test_cases")
os.makedirs(DIR, exist_ok=True)

def w(name, code, subdir=None):
    if subdir:
        d = os.path.join(DIR, subdir)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, name)
    else:
        path = os.path.join(DIR, name)
    with open(path, "w") as f:
        f.write(code)
    print(f"  ✅ {subdir + '/' if subdir else ''}{name}")

print("Batch 6: Files 86-100")

# ── CLEAN CONTROLS (86-92): well-written code, should be mostly PASS ──

w("bm_086.py", '''\
"""Mathematical utility functions.

Provides type-safe, well-documented functions for common math operations.
"""

from typing import Optional


def add(a: float, b: float) -> float:
    """Add two numbers.

    Args:
        a: First number.
        b: Second number.

    Returns:
        Sum of a and b.
    """
    return a + b


def subtract(a: float, b: float) -> float:
    """Subtract b from a.

    Args:
        a: Number to subtract from.
        b: Number to subtract.

    Returns:
        Difference of a and b.
    """
    return a - b


def multiply(a: float, b: float) -> float:
    """Multiply two numbers.

    Args:
        a: First factor.
        b: Second factor.

    Returns:
        Product of a and b.
    """
    return a * b


def divide(a: float, b: float) -> Optional[float]:
    """Divide a by b.

    Args:
        a: Dividend.
        b: Divisor.

    Returns:
        Quotient, or None if b is zero.
    """
    if b == 0:
        return None
    return a / b
''')

w("bm_087.py", '''\
"""String utility functions.

Provides well-documented string manipulation helpers.
"""


def capitalize_words(text: str) -> str:
    """Capitalize the first letter of each word.

    Args:
        text: Input string.

    Returns:
        String with capitalized words.
    """
    return " ".join(word.capitalize() for word in text.split())


def reverse(text: str) -> str:
    """Reverse a string.

    Args:
        text: Input string.

    Returns:
        Reversed string.
    """
    return text[::-1]


def is_palindrome(text: str) -> bool:
    """Check if text is a palindrome.

    Args:
        text: Input string.

    Returns:
        True if palindrome, False otherwise.
    """
    cleaned = text.lower().replace(" ", "")
    return cleaned == cleaned[::-1]


def count_vowels(text: str) -> int:
    """Count vowels in text.

    Args:
        text: Input string.

    Returns:
        Number of vowels.
    """
    return sum(1 for c in text.lower() if c in "aeiou")
''')

w("bm_088.py", '''\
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
''')

w("bm_089.py", '''\
"""Dictionary utility functions.

Well-documented helpers for dict operations.
"""

from typing import Any


def deep_merge(base: dict, override: dict) -> dict:
    """Deep merge two dictionaries.

    Args:
        base: Base dictionary.
        override: Override values.

    Returns:
        Merged dictionary.
    """
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def pick(data: dict, keys: list[str]) -> dict:
    """Pick specific keys from a dictionary.

    Args:
        data: Source dictionary.
        keys: Keys to pick.

    Returns:
        Dictionary with only specified keys.
    """
    return {k: data[k] for k in keys if k in data}


def omit(data: dict, keys: list[str]) -> dict:
    """Omit specific keys from a dictionary.

    Args:
        data: Source dictionary.
        keys: Keys to omit.

    Returns:
        Dictionary without specified keys.
    """
    return {k: v for k, v in data.items() if k not in keys}


def flatten_dict(data: dict, prefix: str = "") -> dict[str, Any]:
    """Flatten nested dict with dot-separated keys.

    Args:
        data: Nested dictionary.
        prefix: Key prefix for recursion.

    Returns:
        Flat dictionary.
    """
    result: dict[str, Any] = {}
    for key, value in data.items():
        full_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            result.update(flatten_dict(value, full_key))
        else:
            result[full_key] = value
    return result
''')

w("bm_090.py", '''\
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
''')

w("bm_091.py", '''\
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
''')

w("bm_092.py", '''\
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
''')

# ── VULNERABLE DEPENDENCIES (93-95): M14 FAIL via requirements.txt ──

w("bm_093.py", '''\
"""Web service with vulnerable dependencies."""
import requests
import flask


def create_app():
    """Create Flask app."""
    app = flask.Flask(__name__)
    return app


def fetch_data(url: str) -> dict:
    """Fetch JSON data from URL.

    Args:
        url: API endpoint.

    Returns:
        Response data.
    """
    response = requests.get(url, timeout=30)
    return response.json()


def health_check() -> dict:
    """Return service health status.

    Returns:
        Health status dict.
    """
    return {"status": "ok"}
''', subdir="bm_093")

w("requirements.txt", "requests==2.25.0\nflask==2.2.0\n", subdir="bm_093")

w("bm_094.py", '''\
"""Data loader with vulnerable YAML dependency."""
import yaml


def load_yaml(path: str) -> dict:
    """Load YAML config file.

    Args:
        path: Path to YAML file.

    Returns:
        Parsed config dict.
    """
    with open(path) as f:
        return yaml.safe_load(f)


def dump_yaml(data: dict, path: str) -> None:
    """Write data to YAML file.

    Args:
        data: Data to write.
        path: Output path.
    """
    with open(path, "w") as f:
        yaml.dump(data, f)
''', subdir="bm_094")

w("requirements.txt", "pyyaml==5.3.1\n", subdir="bm_094")

w("bm_095.py", '''\
"""API client with vulnerable requests."""
import requests


def get(url: str, headers: dict = None) -> dict:
    """Make GET request.

    Args:
        url: Request URL.
        headers: Optional headers.

    Returns:
        Response JSON.
    """
    response = requests.get(url, headers=headers, timeout=30)
    return response.json()


def post(url: str, data: dict, headers: dict = None) -> int:
    """Make POST request.

    Args:
        url: Request URL.
        data: Request body.
        headers: Optional headers.

    Returns:
        Response status code.
    """
    response = requests.post(url, json=data, headers=headers, timeout=30)
    return response.status_code
''', subdir="bm_095")

w("requirements.txt", "requests==2.25.0\nurllib3==1.26.5\n", subdir="bm_095")

# ── SYNTAX ERRORS (96-100): M16 FAIL — intentionally broken Python ──

w("bm_096.py", '''\
"""File with missing colon on function definition."""


def calculate_sum(numbers)
    total = 0
    for n in numbers:
        total += n
    return total
''')

w("bm_097.py", '''\
"""File with unclosed parenthesis."""


def process(data):
    result = (
        data[0] + data[1]
        + data[2] + data[3]

    return result
''')

w("bm_098.py", '''\
"""File with invalid indentation."""


def greet(name):
    message = f"Hello, {name}"
  return message
''')

w("bm_099.py", '''\
"""File with unclosed string."""


def get_message():
    return "This string never ends


def another_function():
    return 42
''')

w("bm_100.py", '''\
"""File with mismatched brackets."""


def compute(items):
    result = [
        item * 2
        for item in items
        if item > 0
    }
    return result
''')

print(f"\\nDone! Created 15 files (+ 3 requirements.txt) in {DIR}/")
print(f"\\nFull benchmark: 100 files total (bm_001 to bm_100)")
print(f"  - bm_001 to bm_085: mixed issues (3-4 FAILs each)")
print(f"  - bm_086 to bm_092: clean controls (mostly PASS)")
print(f"  - bm_093 to bm_095: vulnerable deps (M14 FAIL, in subfolders)")
print(f"  - bm_096 to bm_100: syntax errors (M16 FAIL)")
