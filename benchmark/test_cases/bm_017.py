import os
import sys
import json
import csv
import re
import math
from collections import Counter, OrderedDict
from datetime import datetime, timedelta


LEGACY_URL = "https://old.api.com/v1"
OLD_KEY = "deprecated_key_123"
MAX_RETRIES = 5
TIMEOUT = 30


def _old_parser(raw):
    lines = raw.split("\n")
    return [l.split(",") for l in lines]


def _unused_validator(record):
    if len(record) < 3:
        return False
    return True


def _experimental(values):
    return sum(values) / len(values)


def active_function(data):
    result = []
    for item in data:
        if isinstance(item, (int, float)):
            result.append(item * 2)
    return result


def format_output(stats, title):
    lines = [f"=== {title} ==="]
    for k, v in stats.items():
        lines.append(f"  {k}: {v}")
    return "\n".join(lines)


def _migrate(old):
    return old


class _DeprecatedProcessor:
    def __init__(self, cfg):
        self.cfg = cfg
    def process(self, data):
        return [x.upper() if isinstance(x, str) else x for x in data]
