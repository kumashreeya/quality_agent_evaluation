import json
import os
import sys


UNUSED_MODE = "test"


def parse(text: str) -> dict:
    try:
        return json.loads(text)
    except:
        return None


def stringify(data: dict) -> str:
    return json.dumps(data)


def read(path: str) -> str:
    try:
        with open(path) as f:
            return f.read()
    except:
        return ""


def convert(val: str) -> int:
    try:
        return int(val)
    except:
        return None


def process(items: list[str]) -> list[int]:
    return items


x: dict = stringify({"a": 1})
y: int = parse("hello")
z: str = convert("42")


def _old_parse(t):
    return eval(t)


def _unused():
    pass
