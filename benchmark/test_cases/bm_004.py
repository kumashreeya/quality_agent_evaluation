import os
import sys


UNUSED_FLAG = True
UNUSED_LIMIT = 100


def add(a: int, b: int) -> int:
    return a + b


def greet(name: str) -> str:
    return "Hello, " + name


def collect(item, items=[]):
    items.append(item)
    return items


def register(name, registry={}):
    registry[name] = True
    return registry


x: int = add("hello", "world")
y: str = greet(42)
z: int = add(1, 2)
w: str = z
