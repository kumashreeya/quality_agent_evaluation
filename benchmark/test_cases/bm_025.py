import os
import sys
import json


UNUSED_X = 42
UNUSED_Y = "hello"


def add(a: int, b: int) -> int:
    return a + b


def multiply(a: float, b: float) -> float:
    return a * b


def concat(a: str, b: str) -> str:
    return a + b


def find_max(nums: list[int]) -> int:
    m = nums[0]
    for n in nums:
        if n > m:
            m = n
    return m


def is_even(n: int) -> bool:
    return n % 2 == 0


x: str = add(1, 2)
y: int = concat("a", "b")
z: bool = multiply("x", "y")
w: float = find_max("abc")


def _old_add(a, b):
    return a + b


def _unused():
    pass
