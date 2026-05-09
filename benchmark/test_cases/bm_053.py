import json;import os;import sys


UNUSED_X = None


def parse(text: str) -> dict:
    try:
        return json.loads(text)
    except:
        return "error"


def add(a: int, b: int) -> int:
    return a + b


def collect(val, items=[]):
    items.append(val)
    return items


def update(key, val, store={}):
    store[key] = val
    return store


def safe_div(a, b):
    try:
        return a / b
    except:
        pass


x: str = add(1, 2)
y: int = parse("hello")


def _old():
    pass


def _unused():
    pass
