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
