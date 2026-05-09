"""Test: Run metric runners then apply threshold evaluations."""
from metrics_runner import run_all_metrics
from threshold_tool import evaluate_all, print_all_evaluations

filepath = "test_bad_code.py"
print(f"Running all 16 metrics on: {filepath}\n")

# Step 1: Run all metric runners
raw_results = run_all_metrics(filepath)

# Step 2: Apply threshold evaluations
evaluated = evaluate_all(raw_results)

# Step 3: Print full results
print_all_evaluations(evaluated)
