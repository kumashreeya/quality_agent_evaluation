"""
Test script: runs all 16 metric runners on test_bad_code.py
and prints a summary showing which metrics found issues.
"""

from metrics_runner import run_all_metrics, METRIC_RUNNERS
import json

filepath = "test_bad_code.py"

print("=" * 70)
print(f"Running all 16 metrics on: {filepath}")
print("=" * 70)

results = run_all_metrics(filepath)

print(f"\n{'ID':<6} {'Metric':<35} {'Status':<12} {'Value'}")
print("-" * 70)

for r in results:
    mid = r["metric_id"]
    name = r["metric_name"][:33]
    status = r["status"]
    value = r["value"]
    
    # Color-code: error = red context, completed = show value
    if status == "error":
        print(f"{mid:<6} {name:<35} {'ERROR':<12} {r['raw_output'][:50]}")
    elif status == "skipped":
        print(f"{mid:<6} {name:<35} {'SKIPPED':<12} {r.get('details', {}).get('reason', '')}")
    else:
        print(f"{mid:<6} {name:<35} {'OK':<12} {value}")

print("\n" + "=" * 70)
print("Done. Check individual results for details.")
print("=" * 70)

# Save full results to JSON for inspection
with open("test_results.json", "w") as f:
    # Filter out raw_output to keep the file readable
    clean_results = []
    for r in results:
        clean = {k: v for k, v in r.items() if k != "raw_output"}
        clean_results.append(clean)
    json.dump(clean_results, f, indent=2, default=str)
    print(f"\nFull results saved to: test_results.json")
