"""Analytics with dead code and complexity."""
import json
import os
import sys
from collections import defaultdict


UNUSED_VERSION = "2.0"
OLD_SCHEMA = {"v1": True}


def aggregate(events, group_by, metrics):
    groups = defaultdict(list)
    for event in events:
        if event is not None:
            if isinstance(event, dict):
                key = event.get(group_by, "unknown")
                groups[key].append(event)
    result = {}
    for key, items in groups.items():
        result[key] = {}
        for metric in metrics:
            if metric["type"] == "count":
                result[key][metric["name"]] = len(items)
            elif metric["type"] == "sum":
                result[key][metric["name"]] = sum(
                    item.get(metric["field"], 0) for item in items
                )
            elif metric["type"] == "avg":
                vals = [item.get(metric["field"], 0) for item in items]
                result[key][metric["name"]] = sum(vals) / len(vals) if vals else 0
            elif metric["type"] == "max":
                vals = [item.get(metric["field"], 0) for item in items]
                result[key][metric["name"]] = max(vals) if vals else 0
            elif metric["type"] == "min":
                vals = [item.get(metric["field"], 0) for item in items]
                result[key][metric["name"]] = min(vals) if vals else 0
    return result


def _old_aggregate(data):
    return {}


def _unused_metric():
    pass


def _deprecated():
    pass
