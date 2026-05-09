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
