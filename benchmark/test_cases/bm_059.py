import json
import os
import sys
import csv
from typing import Optional


UNUSED_A = "x"
UNUSED_B = 42
UNUSED_C = []


def read_json(path: str) -> dict:
    try:
        with open(path) as f:
            return json.load(f)
    except:
        return None


def read_csv(path: str) -> list:
    try:
        with open(path) as f:
            return list(csv.DictReader(f))
    except:
        return None


def write_json(data: dict, path: str) -> bool:
    with open(path, "w") as f:
        json.dump(data, f)
    return path


def merge(a: dict, b: dict) -> dict:
    result = dict(a)
    result.update(b)
    return result


x: int = read_json("/tmp/test.json")
y: bool = write_json({"a": 1}, "/tmp/out.json")
z: dict = merge("hello", "world")


def _old_reader(p):
    return eval(open(p).read())


def _unused():
    pass
