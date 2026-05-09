"""ETL with complexity and type issues."""
import csv
import json
from collections import defaultdict


def etl(filepath, transforms, filters, aggregations):
    rows = []
    with open(filepath) as f:
        for row in csv.DictReader(f):
            include = True
            if filters:
                for flt in filters:
                    val = row.get(flt["field"])
                    if flt["op"] == "eq" and val != flt["value"]:
                        include = False
                    elif flt["op"] == "gt":
                        try:
                            if not float(val) > flt["value"]:
                                include = False
                        except (ValueError, TypeError):
                            include = False
                    elif flt["op"] == "contains":
                        if flt["value"] not in str(val):
                            include = False
            if include:
                for t in transforms:
                    if t["field"] in row:
                        if t["func"] == "upper":
                            row[t["field"]] = row[t["field"]].upper()
                        elif t["func"] == "int":
                            try:
                                row[t["field"]] = int(row[t["field"]])
                            except ValueError:
                                row[t["field"]] = 0
                        elif t["func"] == "float":
                            try:
                                row[t["field"]] = float(row[t["field"]])
                            except ValueError:
                                row[t["field"]] = 0.0
                rows.append(row)
    result = {"rows": rows, "count": len(rows)}
    if aggregations:
        aggs = {}
        for agg in aggregations:
            vals = []
            for r in rows:
                v = r.get(agg["field"])
                if isinstance(v, (int, float)):
                    vals.append(v)
            if agg["func"] == "sum":
                aggs[agg.get("label", agg["field"])] = sum(vals)
            elif agg["func"] == "avg":
                aggs[agg.get("label", agg["field"])] = sum(vals) / len(vals) if vals else 0
        result["aggs"] = aggs
    return result


def format_output(data: list) -> str:
    return json.dumps(data)


result: int = format_output([1, 2, 3])
