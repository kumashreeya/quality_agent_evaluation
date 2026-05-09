import os
import sys
import json


UNUSED_A = 42
UNUSED_B = "hello"
UNUSED_C = [1, 2, 3]


def calculate(a: int, b: int) -> int:
    return a + b


def format_name(first: str, last: str) -> str:
    return first + " " + last


def find_max(items: list[int]) -> int:
    best = items[0]
    for x in items:
        if x > best:
            best = x
    return best


def to_upper(text: str) -> str:
    return text.upper()


x: int = calculate("one", "two")
y: str = format_name(1, 2)
z: int = find_max("not_a_list")
w: str = calculate(1, 2)


def _old_calc(a, b):
    return a - b


def _unused():
    pass
