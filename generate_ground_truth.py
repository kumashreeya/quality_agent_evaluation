#!/usr/bin/env python3
"""
=============================================================================
GENERATE GROUND TRUTH — Run all 16 metrics + thresholds on all test files
=============================================================================

Run from your quality_agent directory:
    cd ~/Desktop/quality_agent
    python generate_ground_truth.py

What it does:
    1. Scans benchmark/test_cases/handcrafted/ and benchmark/test_cases/humaneval/
    2. Runs ALL 16 metrics on each .py file using metrics_runner.py
    3. Applies thresholds using threshold_tool.py → PASS / WARN / FAIL
    4. Saves everything to benchmark/ground_truth/ground_truth.json

Output format (ground_truth.json):
    {
        "tc01_command_injection.py": {
            "judgments": {"M1": "PASS", "M2": "PASS", ..., "M16": "PASS"},
            "values": {"M1": 2.0, "M2": 5, ..., "M16": true},
            "fail_metrics": ["M10", "M11"],
            "warn_metrics": ["M4"],
            "pass_metrics": ["M1", "M2", ...],
            "skipped_metrics": [],
            "total_fail": 2,
            "total_warn": 1,
            "total_pass": 13
        },
        ...
    }

Edge cases handled:
    - M14 (pip-audit): looks for requirements.txt in same dir as .py file.
      tc10 lives in its own subfolder (handcrafted/tc10/) with its own
      requirements.txt. All other files have no requirements.txt nearby,
      so M14 skips naturally. No copy/delete hackery needed.
    - M2 (complexipy): can hang on macOS — 120s timeout applied.
    - Errors/skipped metrics: recorded as-is, not counted as FAIL.

Directory structure expected:
    benchmark/test_cases/handcrafted/
        tc01_command_injection.py
        tc02_sql_injection.py
        ...
        tc10/
            tc10_vuln_dependencies.py
            requirements.txt
        tc11_mixed_security.py
        ...
    benchmark/test_cases/humaneval/
        humaneval_000.py
        ...

NOTE: This script imports from metrics_runner.py and threshold_tool.py.
      Both must be in the same directory (quality_agent/).
=============================================================================
"""
import os
import sys
import json
import time
from datetime import datetime

# Import from your existing pipeline
from metrics_runner import run_all_metrics
from threshold_tool import evaluate_all


# ===========================================================================
# CONFIGURATION
# ===========================================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BENCHMARK_DIR = os.path.join(BASE_DIR, "benchmark")
TEST_CASES_DIR = os.path.join(BENCHMARK_DIR, "test_cases")
OUTPUT_DIR = os.path.join(BENCHMARK_DIR, "ground_truth")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "ground_truth.json")

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ===========================================================================
# STEP 1: Collect all test files
# ===========================================================================

def collect_test_files():
    files = []
    if os.path.exists(TEST_CASES_DIR):
        for entry in sorted(os.listdir(TEST_CASES_DIR)):
            entry_path = os.path.join(TEST_CASES_DIR, entry)
            if entry.endswith(".py"):
                files.append((entry, entry_path))
            elif os.path.isdir(entry_path):
                for f in sorted(os.listdir(entry_path)):
                    if f.endswith(".py"):
                        files.append((f, os.path.join(entry_path, f)))
    else:
        print(f"  ⚠ Test cases directory not found: {TEST_CASES_DIR}")
    return files


# ===========================================================================
# STEP 2: No special setup needed
# ===========================================================================
# M14 (pip-audit) looks for requirements.txt in the same directory as the
# .py file. tc10 lives in its own subfolder with its own requirements.txt,
# so M14 finds it automatically for tc10 and skips naturally for all others.
# ===========================================================================


# ===========================================================================
# STEP 3: Run all metrics + thresholds on one file
# ===========================================================================

def evaluate_file(filename, filepath):
    """
    Run all 16 metrics on a single file and apply thresholds.

    Args:
        filename: just the filename (for display and as the dict key)
        filepath: full path to the .py file

    Returns:
        dict with judgments, values, and categorized metric lists
    """
    # Run all 16 metrics
    raw_results = run_all_metrics(filepath)

    # Apply thresholds → adds judgment, findings, measure, source
    evaluated = evaluate_all(raw_results)

    # Build the ground truth entry for this file
    judgments = {}
    values = {}
    fail_metrics = []
    warn_metrics = []
    pass_metrics = []
    skipped_metrics = []
    error_metrics = []

    for r in evaluated:
        mid = r.get("metric_id", "?")
        judgment = r.get("judgment", "ERROR")
        value = r.get("value")
        status = r.get("status", "completed")

        judgments[mid] = judgment
        values[mid] = value

        # Categorize — skipped and error are NOT counted as FAIL
        if status in ("skipped", "error") or judgment == "ERROR":
            skipped_metrics.append(mid)
        elif judgment == "FAIL":
            fail_metrics.append(mid)
        elif judgment == "WARN":
            warn_metrics.append(mid)
        elif judgment == "PASS":
            pass_metrics.append(mid)

    return {
        "judgments": judgments,
        "values": values,
        "fail_metrics": fail_metrics,
        "warn_metrics": warn_metrics,
        "pass_metrics": pass_metrics,
        "skipped_metrics": skipped_metrics,
        "error_metrics": error_metrics,
        "total_fail": len(fail_metrics),
        "total_warn": len(warn_metrics),
        "total_pass": len(pass_metrics),
        "total_skipped": len(skipped_metrics),
    }


# ===========================================================================
# MAIN
# ===========================================================================

def main():
    print("=" * 70)
    print("  GENERATE GROUND TRUTH")
    print("  Running all 16 metrics + thresholds on all test files")
    print("=" * 70)

    # Step 1: Collect files
    print("\n[Step 1] Collecting test files...")
    test_files = collect_test_files()
    print(f"  Found {len(test_files)} test files")

    if not test_files:
        print("  ❌ No test files found. Check your benchmark directory structure.")
        print(f"     Expected: {HANDCRAFTED_DIR}")
        print(f"     Expected: {HUMANEVAL_DIR}")
        sys.exit(1)

    # Step 2: Process each file
    print(f"\n[Step 2] Processing {len(test_files)} files...")
    print("-" * 70)

    ground_truth = {}
    start_time = time.time()

    for i, (filename, filepath) in enumerate(test_files, 1):
        file_start = time.time()
        print(f"  [{i:3d}/{len(test_files)}] {filename}...", end="", flush=True)

        try:
            result = evaluate_file(filename, filepath)
            ground_truth[filename] = result

            elapsed = time.time() - file_start
            p = result["total_pass"]
            w = result["total_warn"]
            f = result["total_fail"]
            s = result["total_skipped"]
            print(f"  ✅ {p}P/{w}W/{f}F/{s}S  ({elapsed:.1f}s)")

        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            ground_truth[filename] = {
                "judgments": {},
                "values": {},
                "fail_metrics": [],
                "warn_metrics": [],
                "pass_metrics": [],
                "skipped_metrics": [],
                "error_metrics": [f"GLOBAL_ERROR: {str(e)}"],
                "total_fail": 0,
                "total_warn": 0,
                "total_pass": 0,
                "total_skipped": 0,
            }

    total_time = time.time() - start_time
    print("-" * 70)

    # Step 3: Save ground truth
    print(f"\n[Step 3] Saving ground truth...")

    # Add metadata
    output = {
        "metadata": {
            "generated_at": datetime.now().isoformat(),
            "total_files": len(ground_truth),
            "total_time_seconds": round(total_time, 1),
            "metrics_per_file": 16,
            "threshold_version": "zero_data_loss_v1",
            "relevant_definition": "FAIL only (WARN treated as non-relevant)",
        },
        "files": ground_truth,
    }

    with open(OUTPUT_FILE, "w") as f:
        json.dump(output, f, indent=2, default=str)

    print(f"  ✅ Saved to: {OUTPUT_FILE}")
    print(f"  File size: {os.path.getsize(OUTPUT_FILE) / 1024:.1f} KB")

    # Step 6: Summary
    print(f"\n{'=' * 70}")
    print("  SUMMARY")
    print(f"{'=' * 70}")
    print(f"  Total files:      {len(ground_truth)}")
    print(f"  Total time:       {total_time:.1f}s ({total_time/len(ground_truth):.1f}s per file)")

    # Aggregate stats
    total_fails = sum(r["total_fail"] for r in ground_truth.values())
    total_warns = sum(r["total_warn"] for r in ground_truth.values())
    total_passes = sum(r["total_pass"] for r in ground_truth.values())
    total_skipped = sum(r["total_skipped"] for r in ground_truth.values())

    print(f"  Total judgments:  {total_passes} PASS, {total_warns} WARN, {total_fails} FAIL, {total_skipped} SKIPPED")

    # Per-metric failure rate
    print(f"\n  Per-metric failure rate across {len(ground_truth)} files:")
    metric_fail_counts = {}
    for filename, result in ground_truth.items():
        for mid in result.get("fail_metrics", []):
            metric_fail_counts[mid] = metric_fail_counts.get(mid, 0) + 1

    for mid in sorted(metric_fail_counts.keys(), key=lambda x: int(x[1:])):
        count = metric_fail_counts[mid]
        pct = count / len(ground_truth) * 100
        bar = "█" * int(pct / 2)
        print(f"    {mid:4s}: {count:3d}/{len(ground_truth)} ({pct:5.1f}%) {bar}")

    # Files with most failures
    print(f"\n  Top 10 files by failure count:")
    sorted_files = sorted(ground_truth.items(), key=lambda x: x[1]["total_fail"], reverse=True)
    for filename, result in sorted_files[:10]:
        fails = ", ".join(result["fail_metrics"]) if result["fail_metrics"] else "none"
        print(f"    {filename:40s}  {result['total_fail']} FAIL  ({fails})")

    print(f"\n{'=' * 70}")
    print("  Ground truth generation complete.")
    print(f"  Next step: run each agent on the same {len(ground_truth)} files,")
    print(f"  then use evaluate_benchmark.py to compute precision/recall/F1.")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    main()
