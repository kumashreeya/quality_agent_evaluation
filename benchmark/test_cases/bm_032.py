import json
import os
import sys


UNUSED_MODE = "debug"


def parse(text: str) -> dict:
    return json.loads(text)


def stringify(data: dict) -> str:
    return json.dumps(data)


def merge(a: dict, b: dict, result={}) -> dict:
    result.update(a)
    result.update(b)
    return result


def safe_int(val):
    try:
        return int(val)
    except:
        return None


def safe_float(val):
    try:
        return float(val)
    except:
        return None


x: int = parse('{"a": 1}')
y: dict = stringify({"b": 2})
z: str = safe_int("hello")


def _old_parse(t):
    return eval(t)


def _unused():
    pass
