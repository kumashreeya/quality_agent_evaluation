#!/usr/bin/env python3
"""
Run from quality_agent/:  python ground_truth_to_csv.py

Converts ground_truth.json → ground_truth.csv

Output format:
    file, M1, M2, M3, M4, M5, M6, M7, M8, M9, M10, M11, M12, M13, M14, M15, M16, total_fail, total_warn, total_pass, fail_metrics
    bm_001.py, PASS, PASS, PASS, WARN, FAIL, FAIL, PASS, PASS, FAIL, FAIL, PASS, PASS, PASS, SKIP, PASS, PASS, 4, 1, 10, "M5,M6,M9,M10"
"""
import os
import json
import csv

BASE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(BASE, "benchmark", "ground_truth", "ground_truth.json")
CSV_PATH = os.path.join(BASE, "benchmark", "ground_truth", "ground_truth.csv")

# All 16 metric IDs in order
METRICS = [f"M{i}" for i in range(1, 17)]

# Load JSON
with open(JSON_PATH) as f:
    data = json.load(f)

files = data["files"]

# Build CSV
rows = []
for filename in sorted(files.keys()):
    fdata = files[filename]
    judgments = fdata.get("judgments", {})
    skipped = fdata.get("skipped_metrics", [])

    row = {"file": filename}
    for mid in METRICS:
        if mid in skipped:
            row[mid] = "SKIP"
        else:
            row[mid] = judgments.get(mid, "N/A")

    row["total_fail"] = fdata.get("total_fail", 0)
    row["total_warn"] = fdata.get("total_warn", 0)
    row["total_pass"] = fdata.get("total_pass", 0)
    row["total_skip"] = fdata.get("total_skipped", 0)
    row["fail_metrics"] = ",".join(fdata.get("fail_metrics", []))
    rows.append(row)

# Write CSV
fieldnames = ["file"] + METRICS + ["total_fail", "total_warn", "total_pass", "total_skip", "fail_metrics"]

with open(CSV_PATH, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print(f"✅ Saved: {CSV_PATH}")
print(f"   {len(rows)} files × {len(METRICS)} metrics")

# Quick summary
fail_counts = {}
for row in rows:
    for mid in METRICS:
        if row[mid] == "FAIL":
            fail_counts[mid] = fail_counts.get(mid, 0) + 1

print(f"\n   Per-metric FAILs:")
for mid in METRICS:
    count = fail_counts.get(mid, 0)
    print(f"     {mid:4s}: {count:3d}/{len(rows)}")
