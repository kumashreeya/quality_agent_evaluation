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
