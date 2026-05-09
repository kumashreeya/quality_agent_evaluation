#!/usr/bin/env python3
"""
=============================================================================
EVALUATE BENCHMARK — Precision / Recall / F1 for all 8 agents
=============================================================================

Run from quality_agent/:
    python evaluate_benchmark.py

Reads:
    benchmark/ground_truth/ground_truth.json
    benchmark/results/agent_*/results.json

Computes per agent:
    - Precision: (selected ∩ relevant) / selected
    - Recall:    (selected ∩ relevant) / relevant
    - F1:        2 × (P × R) / (P + R)

Where "relevant" = metrics that are FAIL in ground truth (WARN = non-relevant)

Outputs:
    benchmark/evaluation/evaluation_results.json
    benchmark/evaluation/evaluation_summary.csv
    Console summary table
=============================================================================
"""
import os
import json
import csv
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GROUND_TRUTH_PATH = os.path.join(BASE_DIR, "benchmark", "ground_truth", "ground_truth.json")
RESULTS_DIR = os.path.join(BASE_DIR, "benchmark", "results")
OUTPUT_DIR = os.path.join(BASE_DIR, "benchmark", "evaluation")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Active metrics (ones that have at least 1 FAIL in ground truth)
# Metrics with 0 FAILs can't contribute to recall
EXCLUDED_FROM_RECALL = set()  # Will be computed dynamically


def load_ground_truth():
    """Load ground truth and identify active metrics."""
    with open(GROUND_TRUTH_PATH) as f:
        data = json.load(f)
    gt = data["files"]

    # Find which metrics have at least 1 FAIL
    metric_fail_counts = {}
    for filename, fdata in gt.items():
        for mid in fdata.get("fail_metrics", []):
            metric_fail_counts[mid] = metric_fail_counts.get(mid, 0) + 1

    active_metrics = set(metric_fail_counts.keys())
    inactive_metrics = set(f"M{i}" for i in range(1, 17)) - active_metrics

    return gt, active_metrics, inactive_metrics, metric_fail_counts


def load_agent_results(agent_id):
    """Load agent results."""
    path = os.path.join(RESULTS_DIR, agent_id, "results.json")
    with open(path) as f:
        return json.load(f)


def compute_file_scores(agent_selected, gt_fail_metrics):
    """
    Compute precision/recall/F1 for one file.

    Args:
        agent_selected: list of metric IDs the agent selected
        gt_fail_metrics: list of metric IDs that are FAIL in ground truth

    Returns:
        dict with precision, recall, f1, tp, fp, fn
    """
    selected = set(agent_selected)
    relevant = set(gt_fail_metrics)

    tp = len(selected & relevant)       # Selected AND relevant (correct)
    fp = len(selected - relevant)       # Selected but NOT relevant (wasted)
    fn = len(relevant - selected)       # Relevant but NOT selected (missed)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "selected": sorted(selected),
        "relevant": sorted(relevant),
        "caught": sorted(selected & relevant),
        "missed": sorted(relevant - selected),
        "wasted": sorted(selected - relevant),
    }


def evaluate_agent(agent_data, ground_truth):
    """
    Evaluate one agent across all files.

    Returns:
        dict with per-file scores, aggregate scores, and metadata
    """
    file_scores = {}
    total_tp = 0
    total_fp = 0
    total_fn = 0
    total_metrics_selected = 0
    total_iterations = 0

    files_evaluated = 0

    for filename, gt_data in ground_truth.items():
        if filename not in agent_data.get("files", {}):
            continue

        agent_file = agent_data["files"][filename]
        agent_selected = agent_file.get("metrics_selected", [])
        gt_fails = gt_data.get("fail_metrics", [])

        scores = compute_file_scores(agent_selected, gt_fails)
        file_scores[filename] = scores

        total_tp += scores["tp"]
        total_fp += scores["fp"]
        total_fn += scores["fn"]
        total_metrics_selected += len(agent_selected)
        total_iterations += agent_file.get("iterations", 1)
        files_evaluated += 1

    # Micro-averaged scores (aggregate across all files)
    micro_precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
    micro_recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
    micro_f1 = (2 * micro_precision * micro_recall / (micro_precision + micro_recall)
                if (micro_precision + micro_recall) > 0 else 0.0)

    # Macro-averaged scores (average of per-file scores)
    if files_evaluated > 0:
        macro_precision = sum(s["precision"] for s in file_scores.values()) / files_evaluated
        macro_recall = sum(s["recall"] for s in file_scores.values()) / files_evaluated
        macro_f1 = sum(s["f1"] for s in file_scores.values()) / files_evaluated
        avg_metrics = total_metrics_selected / files_evaluated
        avg_iterations = total_iterations / files_evaluated
    else:
        macro_precision = macro_recall = macro_f1 = avg_metrics = avg_iterations = 0.0

    return {
        "files_evaluated": files_evaluated,
        "micro": {
            "precision": round(micro_precision, 4),
            "recall": round(micro_recall, 4),
            "f1": round(micro_f1, 4),
            "tp": total_tp,
            "fp": total_fp,
            "fn": total_fn,
        },
        "macro": {
            "precision": round(macro_precision, 4),
            "recall": round(macro_recall, 4),
            "f1": round(macro_f1, 4),
        },
        "avg_metrics_selected": round(avg_metrics, 1),
        "avg_iterations": round(avg_iterations, 1),
        "per_file": file_scores,
    }


def compute_per_metric_recall(agent_data, ground_truth):
    """
    Compute recall per metric: how often does the agent select a metric
    when it would FAIL?
    """
    metric_recall = {}
    all_metrics = [f"M{i}" for i in range(1, 17)]

    for mid in all_metrics:
        # Files where this metric FAILs
        files_where_fail = [
            fname for fname, gt in ground_truth.items()
            if mid in gt.get("fail_metrics", [])
        ]

        if not files_where_fail:
            metric_recall[mid] = {"fail_count": 0, "caught": 0, "recall": None}
            continue

        caught = 0
        for fname in files_where_fail:
            if fname in agent_data.get("files", {}):
                if mid in agent_data["files"][fname].get("metrics_selected", []):
                    caught += 1

        metric_recall[mid] = {
            "fail_count": len(files_where_fail),
            "caught": caught,
            "recall": round(caught / len(files_where_fail), 4) if files_where_fail else 0.0,
        }

    return metric_recall


def main():
    print("=" * 70)
    print("  BENCHMARK EVALUATION")
    print("=" * 70)

    # Load ground truth
    print("\n[1] Loading ground truth...")
    gt, active_metrics, inactive_metrics, metric_fail_counts = load_ground_truth()
    print(f"    Files: {len(gt)}")
    print(f"    Active metrics (have FAILs): {sorted(active_metrics)}")
    print(f"    Inactive metrics (0 FAILs): {sorted(inactive_metrics)}")

    # Find all agent results
    agents = sorted([
        d for d in os.listdir(RESULTS_DIR)
        if os.path.isfile(os.path.join(RESULTS_DIR, d, "results.json"))
    ])
    print(f"\n[2] Found {len(agents)} agent results")

    # Evaluate each agent
    print(f"\n[3] Evaluating...\n")

    all_results = {}
    summary_rows = []

    for agent_id in agents:
        agent_data = load_agent_results(agent_id)
        agent_name = agent_data.get("name", agent_id)
        mode = agent_data.get("mode", "?")
        rag = agent_data.get("rag", "?")

        evaluation = evaluate_agent(agent_data, gt)
        per_metric = compute_per_metric_recall(agent_data, gt)

        all_results[agent_id] = {
            "name": agent_name,
            "mode": mode,
            "rag": rag,
            "evaluation": evaluation,
            "per_metric_recall": per_metric,
        }

        m = evaluation["micro"]
        ma = evaluation["macro"]

        summary_rows.append({
            "agent": agent_id,
            "name": agent_name,
            "mode": mode,
            "rag": rag,
            "micro_precision": m["precision"],
            "micro_recall": m["recall"],
            "micro_f1": m["f1"],
            "macro_precision": ma["precision"],
            "macro_recall": ma["recall"],
            "macro_f1": ma["f1"],
            "avg_metrics": evaluation["avg_metrics_selected"],
            "avg_iterations": evaluation["avg_iterations"],
            "tp": m["tp"],
            "fp": m["fp"],
            "fn": m["fn"],
        })

    # Print summary table
    print("-" * 120)
    print(f"{'Agent':<30} {'Mode':<12} {'RAG':<12} {'Prec':>6} {'Rec':>6} {'F1':>6} {'AvgMet':>7} {'AvgItr':>7} {'TP':>5} {'FP':>5} {'FN':>5}")
    print("-" * 120)

    for row in summary_rows:
        print(f"{row['name']:<30} {row['mode']:<12} {row['rag']:<12} "
              f"{row['micro_precision']:>6.3f} {row['micro_recall']:>6.3f} {row['micro_f1']:>6.3f} "
              f"{row['avg_metrics']:>7.1f} {row['avg_iterations']:>7.1f} "
              f"{row['tp']:>5} {row['fp']:>5} {row['fn']:>5}")

    print("-" * 120)

    # Print per-metric recall comparison
    print(f"\n{'='*70}")
    print("  PER-METRIC RECALL (how often each agent catches a FAIL)")
    print(f"{'='*70}")

    header = f"{'Metric':<6} {'FAILs':>6}"
    for agent_id in agents:
        short = agent_id.replace("agent_", "A").replace("_brain", "1").replace("_papers_rag", "2").replace("_guidelines_rag", "3").replace("_dual_rag", "4")
        header += f"  {agent_id[-15:][:8]:>8}"
    print(header)
    print("-" * len(header))

    for mid in [f"M{i}" for i in range(1, 17)]:
        fail_count = metric_fail_counts.get(mid, 0)
        if fail_count == 0:
            line = f"{mid:<6} {fail_count:>6}"
            for agent_id in agents:
                line += f"  {'  —':>8}"
            print(line)
        else:
            line = f"{mid:<6} {fail_count:>6}"
            for agent_id in agents:
                recall_data = all_results[agent_id]["per_metric_recall"].get(mid, {})
                r = recall_data.get("recall")
                if r is not None:
                    line += f"  {r:>7.1%}"
                else:
                    line += f"  {'  —':>8}"
            print(line)

    # Save detailed results
    output_json = os.path.join(OUTPUT_DIR, "evaluation_results.json")
    with open(output_json, "w") as f:
        json.dump({
            "metadata": {
                "evaluated_at": datetime.now().isoformat(),
                "ground_truth_files": len(gt),
                "agents_evaluated": len(agents),
                "active_metrics": sorted(active_metrics),
                "inactive_metrics": sorted(inactive_metrics),
                "relevant_definition": "FAIL only (WARN = non-relevant)",
            },
            "agents": all_results,
        }, f, indent=2)
    print(f"\n  ✅ Detailed results: {output_json}")

    # Save summary CSV
    output_csv = os.path.join(OUTPUT_DIR, "evaluation_summary.csv")
    with open(output_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=summary_rows[0].keys())
        writer.writeheader()
        writer.writerows(summary_rows)
    print(f"  ✅ Summary CSV: {output_csv}")

    # Key findings
    print(f"\n{'='*70}")
    print("  KEY FINDINGS")
    print(f"{'='*70}")

    best_f1 = max(summary_rows, key=lambda x: x["micro_f1"])
    best_precision = max(summary_rows, key=lambda x: x["micro_precision"])
    best_recall = max(summary_rows, key=lambda x: x["micro_recall"])

    print(f"  Best F1:        {best_f1['name']} ({best_f1['micro_f1']:.3f})")
    print(f"  Best Precision: {best_precision['name']} ({best_precision['micro_precision']:.3f})")
    print(f"  Best Recall:    {best_recall['name']} ({best_recall['micro_recall']:.3f})")

    # Single vs iterative comparison
    single = [r for r in summary_rows if r["mode"] == "single_pass"]
    iterative = [r for r in summary_rows if r["mode"] == "iterative"]

    if single and iterative:
        avg_single_f1 = sum(r["micro_f1"] for r in single) / len(single)
        avg_iter_f1 = sum(r["micro_f1"] for r in iterative) / len(iterative)
        avg_single_prec = sum(r["micro_precision"] for r in single) / len(single)
        avg_iter_prec = sum(r["micro_precision"] for r in iterative) / len(iterative)
        avg_single_rec = sum(r["micro_recall"] for r in single) / len(single)
        avg_iter_rec = sum(r["micro_recall"] for r in iterative) / len(iterative)

        print(f"\n  Single-pass avg: P={avg_single_prec:.3f}  R={avg_single_rec:.3f}  F1={avg_single_f1:.3f}")
        print(f"  Iterative avg:   P={avg_iter_prec:.3f}  R={avg_iter_rec:.3f}  F1={avg_iter_f1:.3f}")

    # RAG comparison
    no_rag = [r for r in summary_rows if r["rag"] == "none"]
    with_rag = [r for r in summary_rows if r["rag"] != "none"]

    if no_rag and with_rag:
        avg_no_rag_f1 = sum(r["micro_f1"] for r in no_rag) / len(no_rag)
        avg_rag_f1 = sum(r["micro_f1"] for r in with_rag) / len(with_rag)
        print(f"\n  No RAG avg F1:   {avg_no_rag_f1:.3f}")
        print(f"  With RAG avg F1: {avg_rag_f1:.3f}")
        print(f"  RAG improvement: {((avg_rag_f1 - avg_no_rag_f1) / avg_no_rag_f1 * 100):+.1f}%")

    print(f"\n{'='*70}")


if __name__ == "__main__":
    main()
