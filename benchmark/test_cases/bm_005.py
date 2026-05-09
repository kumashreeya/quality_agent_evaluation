"""Data processing module."""
import pickle
import json


def load_session(data):
    """Load session from bytes."""
    return pickle.loads(data)


def process_message(raw):
    """Process incoming message."""
    msg = pickle.loads(raw)
    if msg.get("type") == "eval":
        return eval(msg["code"])
    return msg


def safe_parse(text):
    """Parse JSON safely."""
    try:
        return json.loads(text)
    except:
        return None


def batch_load(items=[]):
    """Load batch with mutable default."""
    results = []
    for item in items:
        results.append(pickle.loads(item))
    return results


def _old_parser(data):
    return eval(data)


def _unused_helper():
    pass
