"""Webhook handler with pickle and mutable defaults."""
import pickle
import hashlib
import json


HOOK_SECRET = "webhook_secret_signing_key"


def verify(payload, sig):
    expected = hashlib.md5((HOOK_SECRET + payload).encode()).hexdigest()
    return sig == expected


def process(raw):
    data = pickle.loads(raw)
    return data


def batch(items=[]):
    results = []
    for item in items:
        results.append(pickle.loads(item))
    return results


def parse_json(text):
    try:
        return json.loads(text)
    except:
        return None


def dispatch(event, handlers={}):
    handler = handlers.get(event.get("type"))
    if handler:
        return handler(event)
    return None
