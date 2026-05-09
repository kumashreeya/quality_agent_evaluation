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
