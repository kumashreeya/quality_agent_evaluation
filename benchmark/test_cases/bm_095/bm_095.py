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
