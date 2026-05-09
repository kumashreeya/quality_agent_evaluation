import pickle
import json
import os


UNUSED_PATH = "/tmp/old"


def deserialize(data):
    return pickle.loads(data)


def evaluate(expr):
    return eval(expr)


def execute(code):
    exec(code)


def safe_json(text):
    try:
        return json.loads(text)
    except:
        return None


def transform(val: str) -> int:
    return val.upper()


def convert(x: int) -> str:
    return x + 1


a: int = transform("hello")
b: str = convert(42)


def _old_load(p):
    return pickle.load(open(p, "rb"))


def _unused():
    pass
