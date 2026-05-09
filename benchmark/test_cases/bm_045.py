import math
import os
import sys


UNUSED_PI = 3.14
UNUSED_E = 2.71


def area_circle(r: float) -> float:
    return math.pi * r ** 2


def area_rect(w: float, h: float) -> float:
    return w * h


def volume_sphere(r: float) -> float:
    return (4/3) * math.pi * r ** 3


def distance(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.sqrt((x2-x1)**2 + (y2-y1)**2)


def accumulate(val, total=[0]):
    total[0] += val
    return total[0]


a: str = area_circle(5)
b: int = area_rect("wide", "tall")
c: bool = volume_sphere("big")
d: str = distance(0, 0, 3, 4)


def _old_area(r):
    return 3.14 * r * r


def _unused_vol(r):
    return (4/3) * 3.14 * r ** 3
