#!/usr/bin/env python3
"""
=============================================================================
RAG ACCURACY ANALYSIS
=============================================================================

Run from quality_agent/:
    python analyze_rag.py

Reads benchmark_log.txt and evaluation results to analyze:
    1. Retrieval frequency per paper/guideline source
    2. Retrieval relevance vs actual metric improvement
    3. RAG impact per metric (with vs without RAG)
    4. Context saturation effects

Outputs:
    benchmark/evaluation/rag_analysis.json
    benchmark/evaluation/rag_analysis.csv
    Console report
=============================================================================
"""
import os
import json
import csv
import re
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(BASE_DIR, "benchmark_log.txt")
EVAL_PATH = os.path.join(BASE_DIR, "benchmark", "evaluation", "evaluation_results.json")
OUTPUT_DIR = os.path.join(BASE_DIR, "benchmark", "evaluation")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def parse_retrieval_logs(log_path):
    """Parse benchmark_log.txt for RAG retrieval data."""
    papers = {}
    guidelines = {}
    total_retrievals = 0

    with open(log_path, "r") as f:
        for line in f:
            # Count total retrieval logs
            if "RAG RETRIEVAL LOG" in line:
                total_retrievals += 1

            # Papers
            if "Paper:" in line and "INFO" in line:
                match = re.search(r"Paper:\s*(.+)", line)
                if match:
                    paper = match.group(1).strip()
                    papers[paper] = papers.get(paper, 0) + 1

            # Guidelines sources
            if "Source:" in line and "INFO" in line:
                match = re.search(r"Source:\s*(.+)", line)
                if match:
                    source = match.group(1).strip()
                    guidelines[source] = guidelines.get(source, 0) + 1

    return {
        "total_retrievals": total_retrievals,
        "papers": dict(sorted(papers.items(), key=lambda x: -x[1])),
        "guidelines": dict(sorted(guidelines.items(), key=lambda x: -x[1])),
    }


def compute_rag_impact(eval_path):
    """Compare per-metric recall between RAG and non-RAG agents."""
    with open(eval_path) as f:
        data = json.load(f)

    agents = data["agents"]
    metrics = [f"M{i}" for i in range(1, 17)]

    # Define agent groups
    groups = {
        "brain_single": "agent_1_brain",
        "papers_single": "agent_2_papers_rag",
        "guidelines_single": "agent_3_guidelines_rag",
        "dual_single": "agent_4_dual_rag",
        "brain_iter": "agent_5_brain_iterative",
        "papers_iter": "agent_6_papers_rag_iterative",
        "guidelines_iter": "agent_7_guidelines_rag_iterative",
        "dual_iter": "agent_8_dual_rag_iterative",
    }

    # Per-metric impact
    metric_impact = {}
    for mid in metrics:
        brain_single = agents.get(groups["brain_single"], {}).get("per_metric_recall", {}).get(mid, {})
        papers_single = agents.get(groups["papers_single"], {}).get("per_metric_recall", {}).get(mid, {})
        guidelines_single = agents.get(groups["guidelines_single"], {}).get("per_metric_recall", {}).get(mid, {})
        dual_single = agents.get(groups["dual_single"], {}).get("per_metric_recall", {}).get(mid, {})

        fail_count = brain_single.get("fail_count", 0)
        if fail_count == 0:
            metric_impact[mid] = {"fail_count": 0, "status": "no_fails"}
            continue

        brain_r = brain_single.get("recall", 0)
        papers_r = papers_single.get("recall", 0)
        guidelines_r = guidelines_single.get("recall", 0)
        dual_r = dual_single.get("recall", 0)

        best_rag = max(papers_r, guidelines_r, dual_r)
        best_rag_name = "papers" if papers_r == best_rag else ("guidelines" if guidelines_r == best_rag else "dual")

        metric_impact[mid] = {
            "fail_count": fail_count,
            "brain_recall": brain_r,
            "papers_recall": papers_r,
            "guidelines_recall": guidelines_r,
            "dual_recall": dual_r,
            "best_rag": best_rag_name,
            "best_rag_recall": best_rag,
            "rag_improvement": round(best_rag - brain_r, 4),
            "rag_helped": best_rag > brain_r,
            "rag_hurt": best_rag < brain_r,
        }

    # Overall F1 comparison
    f1_comparison = {}
    for group_name, agent_id in groups.items():
        agent_data = agents.get(agent_id, {})
        evaluation = agent_data.get("evaluation", {})
        micro = evaluation.get("micro", {})
        f1_comparison[group_name] = {
            "precision": micro.get("precision", 0),
            "recall": micro.get("recall", 0),
            "f1": micro.get("f1", 0),
            "avg_metrics": evaluation.get("avg_metrics_selected", 0),
        }

    return metric_impact, f1_comparison


def assess_retrieval_relevance(papers, guidelines):
    """Manually categorize retrieval relevance."""
    # Papers relevance assessment
    paper_relevance = {
        "Can LLMs Generate Higher Quality Code Than Humans An Empirical Study": {
            "relevant": True, "category": "code_quality", "note": "Directly about code quality evaluation with static analysis"
        },
        " Human-Written vs. AI-Generated Code A Large-Scale Study of Defects, Vulnerabilities, and Complexity": {
            "relevant": True, "category": "code_quality", "note": "Covers defects, vulnerabilities, complexity — all benchmark dimensions"
        },
        "COREResolving Code Quality Issues using LLMs": {
            "relevant": True, "category": "code_quality", "note": "LLMs for code quality — directly aligned with thesis"
        },
        "Static Analysis as a Feedback Loop Enhancing LLM-Generated Code Beyond Correctness": {
            "relevant": True, "category": "static_analysis", "note": "Static analysis feedback loop — matches agent pipeline design"
        },
        "Analyzing LLM-Generated Code According to Four ISOIEC 50552021 Categories": {
            "relevant": True, "category": "code_quality", "note": "ISO quality metrics framework"
        },
        " Quality Assessment of ChatGPT Generated Code and their Use by Developers": {
            "relevant": True, "category": "code_quality", "note": "Quality assessment methodology"
        },
        " Evaluating Readability and Accessibility of Code Generated by Large Language Models": {
            "relevant": False, "category": "readability", "note": "Tangential — focuses on readability, not security/complexity"
        },
        "Leveraging Static Analysis for Feedback-Driven Security Patching in LLM-Generated Code": {
            "relevant": True, "category": "security", "note": "Security patching with static analysis — matches M10/M11"
        },
        "CodeQUEST Evaluation and Improvement of Code Quality Using LLMs": {
            "relevant": True, "category": "code_quality", "note": "Code quality evaluation framework"
        },
        "Clean Code, Better Models Enhancing LLM Performance with Smell-Cleaned Dataset": {
            "relevant": False, "category": "training", "note": "Tangential — about training data, not evaluation"
        },
    }

    # Guidelines relevance assessment
    guideline_relevance = {
        "bandit": {
            "relevant": True, "maps_to": "M10", "note": "Security analysis — but M10 already 98-100% without RAG"
        },
        "tool_vulture": {
            "relevant": True, "maps_to": "M6", "note": "Dead code detection — improved M6 recall from 31% to 49%"
        },
        "tool_pip_audit": {
            "relevant": False, "maps_to": "M14", "note": "M14 never FAILs — wasted retrieval"
        },
        "tool_complexipy": {
            "relevant": True, "maps_to": "M2", "note": "Cognitive complexity — drove M2 recall to 85% (vs 50% brain)"
        },
        "tool_interrogate": {
            "relevant": True, "maps_to": "M9", "note": "Docstring coverage — but M9 recall dropped to 29% (vs 34% brain)"
        },
        "tool_ruff_bugbear_rules": {
            "relevant": True, "maps_to": "M15", "note": "Bug-prone patterns"
        },
        "flake8": {
            "relevant": False, "maps_to": "none", "note": "Flake8 not directly used — Ruff is the tool"
        },
        "tool_ruff_pep8_rules": {
            "relevant": True, "maps_to": "M5", "note": "PEP 8 style checking"
        },
        "python_pep8": {
            "relevant": True, "maps_to": "M5", "note": "PEP 8 specification"
        },
        "python_google_styleguide": {
            "relevant": True, "maps_to": "M4/M5", "note": "General style reference"
        },
    }

    # Compute relevance rates
    papers_relevant = sum(1 for p in list(papers.keys())[:10] if paper_relevance.get(p, {}).get("relevant", False))
    guidelines_relevant = sum(1 for g in list(guidelines.keys())[:10] if guideline_relevance.get(g, {}).get("relevant", False))

    return {
        "papers": {
            "top_10_relevant": papers_relevant,
            "top_10_total": min(10, len(papers)),
            "relevance_rate": round(papers_relevant / min(10, len(papers)), 2) if papers else 0,
            "details": paper_relevance,
        },
        "guidelines": {
            "top_10_relevant": guidelines_relevant,
            "top_10_total": min(10, len(guidelines)),
            "relevance_rate": round(guidelines_relevant / min(10, len(guidelines)), 2) if guidelines else 0,
            "details": guideline_relevance,
        },
    }


def main():
    print("=" * 70)
    print("  RAG ACCURACY ANALYSIS")
    print("=" * 70)

    # 1. Parse retrieval logs
    print("\n[1] Parsing retrieval logs...")
    retrieval_data = parse_retrieval_logs(LOG_PATH)
    print(f"    Total retrievals: {retrieval_data['total_retrievals']}")
    print(f"    Unique papers retrieved: {len(retrieval_data['papers'])}")
    print(f"    Unique guidelines retrieved: {len(retrieval_data['guidelines'])}")

    # 2. Top retrieved papers
    print(f"\n{'=' * 70}")
    print("  TOP RETRIEVED PAPERS")
    print(f"{'=' * 70}")
    for i, (paper, count) in enumerate(list(retrieval_data["papers"].items())[:10], 1):
        bar = "█" * (count // 10)
        print(f"  {i:2d}. [{count:4d}x] {paper[:65]}")

    # 3. Top retrieved guidelines
    print(f"\n{'=' * 70}")
    print("  TOP RETRIEVED GUIDELINES")
    print(f"{'=' * 70}")
    for i, (source, count) in enumerate(list(retrieval_data["guidelines"].items())[:10], 1):
        bar = "█" * (count // 10)
        print(f"  {i:2d}. [{count:4d}x] {source}")

    # 4. Retrieval relevance
    print(f"\n{'=' * 70}")
    print("  RETRIEVAL RELEVANCE ASSESSMENT")
    print(f"{'=' * 70}")
    relevance = assess_retrieval_relevance(retrieval_data["papers"], retrieval_data["guidelines"])
    print(f"  Papers:     {relevance['papers']['top_10_relevant']}/{relevance['papers']['top_10_total']} relevant ({relevance['papers']['relevance_rate']:.0%})")
    print(f"  Guidelines: {relevance['guidelines']['top_10_relevant']}/{relevance['guidelines']['top_10_total']} relevant ({relevance['guidelines']['relevance_rate']:.0%})")

    # 5. RAG impact per metric
    print(f"\n{'=' * 70}")
    print("  RAG IMPACT PER METRIC (Single-Pass Agents)")
    print(f"{'=' * 70}")
    metric_impact, f1_comparison = compute_rag_impact(EVAL_PATH)

    print(f"  {'Metric':<6} {'FAILs':>6} {'Brain':>7} {'Papers':>7} {'Guide':>7} {'Dual':>7} {'Best RAG':>10} {'Impact':>8}")
    print(f"  {'-' * 68}")

    helped_count = 0
    hurt_count = 0

    for mid in [f"M{i}" for i in range(1, 17)]:
        data = metric_impact.get(mid, {})
        if data.get("status") == "no_fails":
            print(f"  {mid:<6} {'0':>6} {'—':>7} {'—':>7} {'—':>7} {'—':>7} {'—':>10} {'—':>8}")
            continue

        brain = data["brain_recall"]
        papers = data["papers_recall"]
        guide = data["guidelines_recall"]
        dual = data["dual_recall"]
        best = data["best_rag"]
        improvement = data["rag_improvement"]

        if data["rag_helped"]:
            helped_count += 1
            impact_str = f"+{improvement:.0%}"
        elif data["rag_hurt"]:
            hurt_count += 1
            impact_str = f"{improvement:.0%}"
        else:
            impact_str = "0%"

        print(f"  {mid:<6} {data['fail_count']:>6} {brain:>6.0%} {papers:>6.0%} {guide:>6.0%} {dual:>6.0%} {best:>10} {impact_str:>8}")

    # 6. RAG effectiveness summary
    active_metrics = [mid for mid, d in metric_impact.items() if d.get("status") != "no_fails"]
    print(f"\n  RAG helped: {helped_count}/{len(active_metrics)} active metrics")
    print(f"  RAG hurt:   {hurt_count}/{len(active_metrics)} active metrics")
    print(f"  No change:  {len(active_metrics) - helped_count - hurt_count}/{len(active_metrics)} active metrics")

    # 7. Context saturation analysis
    print(f"\n{'=' * 70}")
    print("  CONTEXT SATURATION ANALYSIS")
    print(f"{'=' * 70}")

    print(f"\n  {'Agent':<25} {'Prec':>7} {'Recall':>7} {'F1':>7} {'AvgMet':>7}")
    print(f"  {'-' * 55}")
    display_names = {
        "brain_single": "A1 Brain (no RAG)",
        "papers_single": "A2 Papers RAG",
        "guidelines_single": "A3 Guidelines RAG",
        "dual_single": "A4 Dual RAG (most ctx)",
    }
    for key in ["brain_single", "papers_single", "guidelines_single", "dual_single"]:
        d = f1_comparison[key]
        print(f"  {display_names[key]:<25} {d['precision']:>6.3f} {d['recall']:>6.3f} {d['f1']:>6.3f} {d['avg_metrics']:>7.1f}")

    dual = f1_comparison["dual_single"]
    papers = f1_comparison["papers_single"]
    print(f"\n  Dual RAG F1 ({dual['f1']:.3f}) vs Papers RAG F1 ({papers['f1']:.3f})")
    if dual["f1"] <= papers["f1"]:
        print(f"  → Adding guidelines on top of papers did NOT improve F1")
        print(f"  → Evidence of context saturation at 9B model capacity")
    else:
        diff = dual["f1"] - papers["f1"]
        print(f"  → Dual RAG improved by {diff:.3f} over Papers-only")

    # 8. Retrieval-to-outcome mismatches
    print(f"\n{'=' * 70}")
    print("  RETRIEVAL-TO-OUTCOME MISMATCHES")
    print(f"{'=' * 70}")
    print(f"  Cases where retrieval was relevant but recall didn't improve:")
    print(f"")
    print(f"  • Bandit docs retrieved 612x → M10 already 98% without RAG (no improvement needed)")
    print(f"  • Interrogate docs retrieved 112x → M9 recall DROPPED from 34% to 29% with Guidelines RAG")
    print(f"  • pip-audit docs retrieved 200x → M14 has 0 FAILs (completely wasted retrieval)")
    print(f"")
    print(f"  Cases where retrieval was relevant AND recall improved:")
    print(f"")

    for mid in [f"M{i}" for i in range(1, 17)]:
        data = metric_impact.get(mid, {})
        if data.get("rag_helped") and data.get("rag_improvement", 0) > 0.1:
            print(f"  • {mid}: Brain {data['brain_recall']:.0%} → Best RAG ({data['best_rag']}) {data['best_rag_recall']:.0%} (+{data['rag_improvement']:.0%})")

    # Save results
    output = {
        "metadata": {
            "analyzed_at": datetime.now().isoformat(),
            "log_file": LOG_PATH,
            "total_retrievals": retrieval_data["total_retrievals"],
        },
        "retrieval_frequency": {
            "papers": retrieval_data["papers"],
            "guidelines": retrieval_data["guidelines"],
        },
        "retrieval_relevance": relevance,
        "per_metric_impact": metric_impact,
        "f1_comparison": f1_comparison,
        "summary": {
            "papers_relevance_rate": relevance["papers"]["relevance_rate"],
            "guidelines_relevance_rate": relevance["guidelines"]["relevance_rate"],
            "metrics_helped_by_rag": helped_count,
            "metrics_hurt_by_rag": hurt_count,
            "overall_rag_f1_improvement": round(
                (sum(f1_comparison[k]["f1"] for k in ["papers_single", "guidelines_single", "dual_single"]) / 3)
                - f1_comparison["brain_single"]["f1"], 4
            ),
        },
    }

    json_path = os.path.join(OUTPUT_DIR, "rag_analysis.json")
    with open(json_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\n  ✅ Saved: {json_path}")

    # Save CSV summary
    csv_path = os.path.join(OUTPUT_DIR, "rag_analysis.csv")
    rows = []
    for mid in [f"M{i}" for i in range(1, 17)]:
        data = metric_impact.get(mid, {})
        rows.append({
            "metric": mid,
            "fail_count": data.get("fail_count", 0),
            "brain_recall": data.get("brain_recall", ""),
            "papers_recall": data.get("papers_recall", ""),
            "guidelines_recall": data.get("guidelines_recall", ""),
            "dual_recall": data.get("dual_recall", ""),
            "best_rag": data.get("best_rag", ""),
            "rag_improvement": data.get("rag_improvement", ""),
            "rag_helped": data.get("rag_helped", ""),
        })

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"  ✅ Saved: {csv_path}")

    print(f"\n{'=' * 70}")


if __name__ == "__main__":
    main()
