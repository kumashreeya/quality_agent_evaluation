"""Report builder with complexity and dead code."""
import json
import os
import sys
from collections import defaultdict


UNUSED_TEMPLATE = "v1"


def build(data, spec, config, auth):
    if auth.get("role") not in config.get("allowed", []):
        return {"error": "forbidden"}
    sections = []
    for section in spec.get("sections", []):
        if section["type"] == "table":
            rows = []
            for record in data:
                if section.get("filter"):
                    match = True
                    for fk, fv in section["filter"].items():
                        if record.get(fk) != fv:
                            match = False
                    if not match:
                        continue
                row = {}
                for col in section.get("cols", []):
                    if col.get("computed"):
                        if col["computed"] == "sum":
                            row[col["name"]] = sum(record.get(f, 0) for f in col["fields"])
                    else:
                        row[col["name"]] = record.get(col["field"], "")
                rows.append(row)
            sections.append({"title": section["title"], "rows": rows})
        elif section["type"] == "summary":
            summary = {}
            for agg in section.get("aggs", []):
                vals = [r.get(agg["field"], 0) for r in data]
                if agg["func"] == "sum":
                    summary[agg["label"]] = sum(vals)
                elif agg["func"] == "avg":
                    summary[agg["label"]] = sum(vals) / len(vals) if vals else 0
            sections.append({"title": section["title"], "summary": summary})
    return {"sections": sections}


def _old_builder(data):
    return str(data)


def _unused():
    pass
