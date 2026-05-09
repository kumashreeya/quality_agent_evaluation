import json
import csv
import os
import sys
from collections import defaultdict


OLD_FORMAT = "v1"
UNUSED_LIMIT = 500


def transform(records, pipeline, options):
    results = []
    errors = []
    for idx, record in enumerate(records):
        try:
            current = dict(record)
            for stage in pipeline:
                if stage["type"] == "filter":
                    field = stage["field"]
                    if field in current:
                        op = stage.get("op", "eq")
                        val = stage["value"]
                        if op == "eq":
                            if current[field] != val:
                                current = None
                                break
                        elif op == "gt":
                            if not current[field] > val:
                                current = None
                                break
                        elif op == "lt":
                            if not current[field] < val:
                                current = None
                                break
                        elif op == "in":
                            if current[field] not in val:
                                current = None
                                break
                elif stage["type"] == "rename":
                    if stage["from"] in current:
                        current[stage["to"]] = current.pop(stage["from"])
                elif stage["type"] == "compute":
                    vals = [current.get(f, 0) for f in stage.get("fields", [])]
                    if stage.get("op") == "sum":
                        current[stage["output"]] = sum(vals)
                    elif stage.get("op") == "avg":
                        current[stage["output"]] = sum(vals) / len(vals) if vals else 0
            if current is not None:
                results.append(current)
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})
    return {"results": results, "errors": errors}


def _old_transform(data):
    return data


def _format_v1(data):
    return str(data)
