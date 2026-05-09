#!/usr/bin/env python3
"""
=============================================================================
OVERNIGHT BENCHMARK RUNNER — Full Pipeline
=============================================================================

Run before bed:
    cd ~/Desktop/quality_agent
    nohup python run_benchmark.py > benchmark_log.txt 2>&1 &

Or just:
    python run_benchmark.py

Full pipeline per agent:
    Single-pass (A1-A4): P1 → run metrics → thresholds → P2 report
    Iterative (A5-A8):   P1 → run metrics → thresholds → P2 → P3 review
                         → if RUN_MORE: run more → thresholds → P2 → P3
                         → repeat until DONE or 5 iterations

Saves incrementally to benchmark/results/agent_X/results.json
Resume support: skips files already completed if script crashes.

Estimated time: ~5-6 hours total
=============================================================================
"""
import os
import sys
import json
import time
import re
from datetime import datetime

# Pipeline imports
from metrics_runner import run_selected_metrics
from threshold_tool import evaluate_all, format_threshold_results_for_prompt
from config import call_llm, generate_rag_query, search_papers_rag, search_guidelines_rag


# ===========================================================================
# CONSTANTS
# ===========================================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAX_ITERATIONS = 5

ALL_METRIC_IDS = [
    "M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8",
    "M9", "M10", "M11", "M12", "M13", "M14", "M15", "M16"
]

AVAILABLE_METRICS = """M1:  Cyclomatic Complexity — counts independent paths through the code. High = hard to test. Tool: Radon.
M2:  Cognitive Complexity — measures how hard the code is for a human to read. Penalizes nesting. Tool: Complexipy.
M3:  Maintainability Index — composite score combining complexity, lines, and comments. Tool: Radon.
M4:  Pylint Aggregate Score — overall code quality score (0-10) checking errors, style, refactoring. Tool: Pylint.
M5:  Style Violations (PEP 8) — checks if code follows Python's official style guide. Tool: Ruff.
M6:  Dead Code — finds unused imports, functions, variables. Tool: Vulture.
M7:  Code Duplication — detects copy-pasted code blocks. Tool: Pylint R0801.
M8:  Type Errors — checks type hint correctness. Tool: Mypy.
M9:  Docstring Coverage — percentage of public functions/classes with docstrings. Tool: Interrogate.
M10: Bandit Security Findings — detects common security issues (pickle, subprocess, SQL injection). Tool: Bandit.
M11: Semgrep Security Patterns — scans for vulnerabilities using security-audit ruleset. Tool: Semgrep.
M12: OWASP Top 10 Hits — detects the 10 most critical web security risks. Tool: Semgrep.
M13: Hardcoded Secrets — finds passwords, API keys, tokens in source code. Tool: detect-secrets.
M14: Dependency CVEs — checks third-party libraries for known vulnerabilities. Tool: pip-audit. Requires requirements.txt.
M15: Bug-Prone Patterns — detects code that is valid but almost certainly wrong (mutable defaults, bare excepts). Tool: Ruff.
M16: Compilation Check — checks if the file is valid Python syntax. Tool: py_compile."""


# ===========================================================================
# P1 PROMPT TEMPLATE (base + RAG variants)
# ===========================================================================

P1_TEMPLATE = """[CONTEXT]
You are a Python code quality analyst. You are given a Python source file to analyze.
Your job is to examine the code and select which quality metrics should be run on it.
You must select ONLY the metrics that are relevant to the code — not all 16 every time.
The code is Python only. No other languages.

[OBJECTIVE]
Analyze the provided Python code and select the most relevant quality metrics from the list below.
Consider what the code does, what patterns it uses, and what risks it may have.
For example:
- Code with deeply nested logic → complexity metrics
- Code with user input or network calls → security metrics
- Code with no docstrings → documentation metrics
- Code with type hints → type checking metrics
- Code with repeated blocks → duplication metrics

{RAG_SECTION}[AVAILABLE METRICS]
""" + AVAILABLE_METRICS + """

[STYLE]
Think step by step. First understand what the code does, then identify which quality dimensions are relevant, then select metrics.

[TONE]
Precise and analytical. No unnecessary explanation.

[AUDIENCE]
A downstream automated pipeline that will parse your response and run the selected metrics.

[RESPONSE FORMAT]
You MUST respond in EXACTLY this format, nothing else:

METRICS: M16, M4, M5, M10
REASONING: Brief explanation of why these metrics were selected based on the code.

Rules:
- Always include M16 (compilation check) as the first metric.
- List metric IDs separated by commas.
- Only select metrics relevant to the code. Do not select all 16.
- Do not include any other text, headers, or formatting.
- M14 only if a requirements.txt file exists in the same directory.

[CODE TO ANALYZE]
```python
{CODE}
```"""


# ===========================================================================
# P2 PROMPT TEMPLATE (identical for all agents)
# ===========================================================================

P2_TEMPLATE = """[CONTEXT]
You are a Python code quality analyst. You have run quality metrics on a Python source file using automated tools. Each metric has been evaluated with a judgment (PASS/WARN/FAIL), a value, detailed findings, and the measure used. Your job is to write a quality report based on these results.

[OBJECTIVE]
Write a structured quality report for the analyzed Python code. The report should explain what was found, why it matters, and what should be improved. Cover every metric that was run — do not skip any. Group findings by category (complexity, code quality, security, reliability).

[STYLE]
Write in clear paragraphs. For each metric: state the judgment, explain the value, list the key findings, and note what the measure is. End with an overall assessment.

[TONE]
Professional and constructive. Point out problems clearly but also acknowledge what is good.

[AUDIENCE]
A software developer who wants to understand the quality of their code and know what to fix.

[RESPONSE FORMAT]
You MUST respond using this structure:

## Quality Report

### Overall Assessment
[Overall PASS/WARN/FAIL with summary counts — e.g., "4 PASS, 2 WARN, 10 FAIL"]

### Complexity
[M1, M2, M3 results if run — judgment, value, key findings]

### Code Quality
[M4, M5, M6, M7, M8, M9 results if run — judgment, value, key findings]

### Security
[M10, M11, M12, M13, M14 results if run — judgment, value, key findings]

### Reliability
[M15, M16 results if run — judgment, value, key findings]

### Recommendations
[Top issues to fix, ordered by severity — most critical first]

[INPUT]
```python
{CODE}
```

{THRESHOLD_RESULTS}"""


# ===========================================================================
# P3 PROMPT TEMPLATE (for iterative agents)
# ===========================================================================

P3_TEMPLATE = """[CONTEXT]
You are a Python code quality analyst. You have already analyzed a Python source file, run some metrics, and generated a quality report. Your job is to review the report and decide if any additional metrics would reveal problems that the current analysis has MISSED.

[OBJECTIVE]
Review the quality report and the code. Your job is NOT to ensure all metrics are run. Running metrics for completeness is wasteful. Your job is to decide if any unrun metric would:

1. Reveal a NEW category of problem not already covered by current findings
2. Change the overall severity assessment (e.g., a PASS metric that should actually be FAIL)
3. Contradict an existing finding (e.g., tool X says PASS but tool Y would say FAIL on the same issue)

If the current report already captures the code's main quality issues and additional metrics would only confirm what is already known, STOP. Do NOT request a metric just because it has not been run. Redundant coverage is waste, not thoroughness.

Ask yourself for each unrun metric:
- "What specific NEW problem would this metric find that is NOT already in the report?"
- "Can I point to specific lines of code that suggest this uncovered problem exists?"
- If the answer is "it would probably return PASS" or "the report already covers this concern through another metric" → do NOT request it.

{P3_RAG_SECTION}[AVAILABLE METRICS]
""" + AVAILABLE_METRICS + """

[STYLE]
Think step by step. First summarize what problems the current report already covers. Then for each unrun metric, ask whether it would reveal something genuinely new. Only request metrics where you can identify a specific uncovered gap.

[TONE]
Precise and analytical. No unnecessary explanation.

[AUDIENCE]
A downstream automated pipeline that will parse your response and either run more metrics or finalize the report.

[RESPONSE FORMAT]
You MUST respond in EXACTLY one of these two formats, nothing else:

Format 1 — if the current findings are sufficient:
DECISION: DONE
REASONING: The report covers [list the quality dimensions already addressed]. No unrun metric would reveal a new category of problem not already captured.

Format 2 — if a specific uncovered gap exists:
DECISION: RUN_MORE
METRICS: M8, M12
REASONING: [For EACH metric, explain what specific NEW problem it would find and cite the code lines that suggest this problem exists. Do NOT request metrics that would likely return PASS.]

Rules:
- Only select from the NOT YET RUN list.
- Do not re-run metrics that have already been completed.
- Do not request a metric unless you can explain what NEW finding it would produce.
- A metric that would likely confirm an existing PASS is not worth running.
- Do not include any other text, headers, or formatting.

[INPUT]
```python
{CODE}
```

[CURRENT REPORT]
{CURRENT_REPORT}

[METRICS STATUS]
METRICS ALREADY RUN: {METRICS_RUN}
METRICS NOT YET RUN: {METRICS_NOT_RUN}"""


# ===========================================================================
# RAG SECTION BUILDERS
# ===========================================================================

def build_p1_rag_section(rag_type, papers_ctx="", guidelines_ctx=""):
    """Build the RAG section for P1 prompt."""
    if rag_type == "none":
        return ""
    elif rag_type == "papers":
        return (f"[RETRIEVED CONTEXT]\n"
                f"Use the following research context retrieved from peer-reviewed papers "
                f"to inform your metric selection:\n\n{papers_ctx}\n\n")
    elif rag_type == "guidelines":
        return (f"[RETRIEVED CONTEXT]\n"
                f"Use the following guidelines context retrieved from coding standards "
                f"and tool documentation to inform your metric selection:\n\n{guidelines_ctx}\n\n")
    elif rag_type == "dual":
        return (f"[RETRIEVED CONTEXT — RESEARCH PAPERS]\n"
                f"The following context was retrieved from peer-reviewed research papers "
                f"on code quality and evaluation:\n\n{papers_ctx}\n\n"
                f"[RETRIEVED CONTEXT — CODING STANDARDS AND TOOL DOCUMENTATION]\n"
                f"The following context was retrieved from coding standards (PEP 8, PEP 257, OWASP) "
                f"and tool documentation:\n\n{guidelines_ctx}\n\n")
    return ""


def build_p3_rag_section(rag_type, papers_ctx="", guidelines_ctx=""):
    """Build the RAG section for P3 prompt."""
    if rag_type == "none":
        return ""
    elif rag_type == "papers":
        return (f"[RETRIEVED CONTEXT]\n"
                f"Use the following context to inform your review:\n\n{papers_ctx}\n\n")
    elif rag_type == "guidelines":
        return (f"[RETRIEVED CONTEXT]\n"
                f"Use the following context to inform your review:\n\n{guidelines_ctx}\n\n")
    elif rag_type == "dual":
        return (f"[RETRIEVED CONTEXT — RESEARCH PAPERS]\n"
                f"The following research context may highlight quality dimensions not yet covered:"
                f"\n\n{papers_ctx}\n\n"
                f"[RETRIEVED CONTEXT — CODING STANDARDS & TOOL DOCS]\n"
                f"The following coding standards context may highlight specific rules not yet checked:"
                f"\n\n{guidelines_ctx}\n\n")
    return ""


# ===========================================================================
# PARSERS
# ===========================================================================

def parse_p1_response(response):
    """Parse METRICS: and REASONING: from LLM P1 response."""
    if not response or not response.strip():
        return [], ""
    metrics = []
    reasoning = ""
    lines = response.strip().split("\n")

    # Tier 1: METRICS: line
    for line in lines:
        stripped = line.strip()
        if stripped.upper().startswith("METRICS:"):
            for part in stripped.split(":", 1)[1].strip().split(","):
                part = part.strip().upper()
                if part in ALL_METRIC_IDS:
                    metrics.append(part)
        if stripped.upper().startswith("REASONING:"):
            reasoning = stripped.split(":", 1)[1].strip()
    if metrics:
        return metrics, reasoning

    # Tier 2: Comma-separated
    for line in lines:
        parts = line.strip().split(",")
        if len(parts) >= 2:
            temp = [p.strip().upper() for p in parts if p.strip().upper() in ALL_METRIC_IDS]
            if len(temp) >= 2:
                return temp, reasoning

    # Tier 3: Regex
    found = re.findall(r'\bM(1[0-6]|[1-9])\b', response)
    if found:
        return list(dict.fromkeys(["M" + m for m in found])), reasoning
    return [], reasoning


def parse_p3_response(response):
    """Parse P3 decision."""
    if not response or not response.strip():
        return "DONE", [], ""
    decision = "DONE"
    metrics = []
    reasoning = ""
    for line in response.strip().split("\n"):
        stripped = line.strip()
        if stripped.upper().startswith("DECISION:"):
            val = stripped.split(":", 1)[1].strip().upper()
            decision = "RUN_MORE" if "RUN_MORE" in val else "DONE"
        if stripped.upper().startswith("METRICS:"):
            for part in stripped.split(":", 1)[1].strip().split(","):
                part = part.strip().upper()
                if part in ALL_METRIC_IDS:
                    metrics.append(part)
        if stripped.upper().startswith("REASONING:"):
            reasoning = stripped.split(":", 1)[1].strip()
    return decision, metrics, reasoning


# ===========================================================================
# AGENT CONFIGS
# ===========================================================================

AGENTS = [
    {"id": "agent_1_brain",                  "name": "A1 Brain",           "mode": "single_pass", "rag": "none"},
    {"id": "agent_2_papers_rag",             "name": "A2 Papers RAG",     "mode": "single_pass", "rag": "papers"},
    {"id": "agent_3_guidelines_rag",         "name": "A3 Guidelines RAG", "mode": "single_pass", "rag": "guidelines"},
    {"id": "agent_4_dual_rag",               "name": "A4 Dual RAG",       "mode": "single_pass", "rag": "dual"},
    {"id": "agent_5_brain_iterative",        "name": "A5 Brain Iter",     "mode": "iterative",   "rag": "none"},
    {"id": "agent_6_papers_rag_iterative",   "name": "A6 Papers Iter",    "mode": "iterative",   "rag": "papers"},
    {"id": "agent_7_guidelines_rag_iterative","name": "A7 Guidelines Iter","mode": "iterative",   "rag": "guidelines"},
    {"id": "agent_8_dual_rag_iterative",     "name": "A8 Dual Iter",      "mode": "iterative",   "rag": "dual"},
]


# ===========================================================================
# RUN ONE AGENT ON ONE FILE — FULL PIPELINE
# ===========================================================================

def run_agent_on_file(code, filepath, agent_config):
    """
    Run the complete agent pipeline on one file.

    Single-pass: P1 → run metrics → thresholds → P2 report
    Iterative:   P1 → run metrics → thresholds → P2 → P3 → loop

    Returns dict with metrics_selected, iterations, report, etc.
    """
    rag_type = agent_config["rag"]

    # ── Get RAG context if needed ──
    papers_ctx = ""
    guidelines_ctx = ""
    if rag_type in ("papers", "dual"):
        rag_query = generate_rag_query(code)
        papers_ctx = search_papers_rag(rag_query)
    if rag_type in ("guidelines", "dual"):
        if not papers_ctx:  # query not generated yet
            rag_query = generate_rag_query(code)
        guidelines_ctx = search_guidelines_rag(rag_query)

    # ── P1: Select metrics ──
    rag_section = build_p1_rag_section(rag_type, papers_ctx, guidelines_ctx)
    p1_prompt = P1_TEMPLATE.replace("{RAG_SECTION}", rag_section).replace("{CODE}", code)
    p1_response = call_llm(p1_prompt)
    metrics, reasoning = parse_p1_response(p1_response)

    if not metrics:
        metrics = ["M16"]
        reasoning = "Default: LLM response could not be parsed"

    all_metrics = list(metrics)
    iteration_log = [{"iteration": 1, "metrics_selected": list(metrics), "reasoning": reasoning}]

    # ── Run metrics ──
    raw_results = run_selected_metrics(filepath, metrics)

    # ── Apply thresholds ──
    all_evaluated = evaluate_all(raw_results)

    # ── P2: Generate report ──
    results_text = format_threshold_results_for_prompt(all_evaluated)
    p2_prompt = P2_TEMPLATE.replace("{CODE}", code).replace("{THRESHOLD_RESULTS}", results_text)
    report = call_llm(p2_prompt)

    total_iterations = 1

    # ── P3 loop for iterative agents ──
    if agent_config["mode"] == "iterative":
        for iteration in range(2, MAX_ITERATIONS + 1):
            metrics_run = sorted(set(all_metrics))
            metrics_not_run = [m for m in ALL_METRIC_IDS if m not in metrics_run]

            if not metrics_not_run:
                iteration_log.append({"iteration": iteration, "decision": "ALL_RUN"})
                break

            # Build P3 prompt
            p3_rag = build_p3_rag_section(rag_type, papers_ctx, guidelines_ctx)
            p3_prompt = (P3_TEMPLATE
                         .replace("{P3_RAG_SECTION}", p3_rag)
                         .replace("{CODE}", code)
                         .replace("{CURRENT_REPORT}", report)
                         .replace("{METRICS_RUN}", ", ".join(metrics_run))
                         .replace("{METRICS_NOT_RUN}", ", ".join(metrics_not_run)))

            p3_response = call_llm(p3_prompt)
            decision, new_metrics, p3_reasoning = parse_p3_response(p3_response)

            iteration_log.append({
                "iteration": iteration,
                "decision": decision,
                "new_metrics": new_metrics,
                "reasoning": p3_reasoning,
            })

            if decision == "DONE" or not new_metrics:
                total_iterations = iteration
                break

            # Run additional metrics
            additional_results = run_selected_metrics(filepath, new_metrics)
            raw_results.extend(additional_results)
            all_metrics.extend(new_metrics)

            # Re-evaluate ALL results
            all_evaluated = evaluate_all(raw_results)

            # Generate new P2 report
            results_text = format_threshold_results_for_prompt(all_evaluated)
            p2_prompt = P2_TEMPLATE.replace("{CODE}", code).replace("{THRESHOLD_RESULTS}", results_text)
            report = call_llm(p2_prompt)

            total_iterations = iteration

    # ── Build result ──
    return {
        "metrics_selected": sorted(set(all_metrics)),
        "total_metrics": len(set(all_metrics)),
        "iterations": total_iterations,
        "iteration_log": iteration_log,
        "report_length": len(report) if report else 0,
    }


# ===========================================================================
# COLLECT TEST FILES
# ===========================================================================

def collect_test_files():
    """Find all .py files in benchmark/test_cases/."""
    test_dir = os.path.join(BASE_DIR, "benchmark", "test_cases")
    files = []
    if os.path.exists(test_dir):
        for entry in sorted(os.listdir(test_dir)):
            entry_path = os.path.join(test_dir, entry)
            if entry.endswith(".py"):
                files.append((entry, entry_path))
            elif os.path.isdir(entry_path):
                for f in sorted(os.listdir(entry_path)):
                    if f.endswith(".py"):
                        files.append((f, os.path.join(entry_path, f)))
    return files


# ===========================================================================
# SAVE / LOAD RESULTS (incremental + resume)
# ===========================================================================

def get_results_path(agent_id):
    return os.path.join(BASE_DIR, "benchmark", "results", agent_id, "results.json")


def load_existing_results(agent_id):
    """Load existing results for resume support."""
    path = get_results_path(agent_id)
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return None


def save_results(agent_id, data):
    """Save results incrementally."""
    path = get_results_path(agent_id)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


# ===========================================================================
# MAIN
# ===========================================================================

def main():
    print("=" * 70)
    print("  OVERNIGHT BENCHMARK RUNNER — Full Pipeline")
    print("  8 agents × 95 files = 760 evaluations")
    print(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    test_files = collect_test_files()
    print(f"\n  Found {len(test_files)} test files")

    if not test_files:
        print("  ❌ No test files found!")
        sys.exit(1)

    total_start = time.time()

    for agent_config in AGENTS:
        agent_id = agent_config["id"]
        agent_name = agent_config["name"]

        print(f"\n{'=' * 70}")
        print(f"  {agent_name} ({agent_config['mode']} | {agent_config['rag']})")
        print(f"  Started: {datetime.now().strftime('%H:%M:%S')}")
        print(f"{'=' * 70}")

        # Resume support
        existing = load_existing_results(agent_id)
        completed = set(existing["files"].keys()) if existing else set()
        if completed:
            print(f"  Resuming: {len(completed)} files already done")

        results_data = {
            "agent": agent_id,
            "name": agent_name,
            "mode": agent_config["mode"],
            "rag": agent_config["rag"],
            "started_at": datetime.now().isoformat(),
            "files": existing["files"] if existing else {},
        }

        agent_start = time.time()
        agent_errors = 0

        for i, (filename, filepath) in enumerate(test_files, 1):
            if filename in completed:
                continue

            file_start = time.time()
            print(f"  [{i:3d}/{len(test_files)}] {filename}...", end="", flush=True)

            try:
                with open(filepath, "r") as f:
                    code = f.read()

                result = run_agent_on_file(code, filepath, agent_config)
                results_data["files"][filename] = result

                elapsed = time.time() - file_start
                n = result["total_metrics"]
                it = result["iterations"]
                print(f"  {n} metrics, {it} iter  ({elapsed:.1f}s)")

            except Exception as e:
                elapsed = time.time() - file_start
                agent_errors += 1
                print(f"  ❌ {e}  ({elapsed:.1f}s)")
                results_data["files"][filename] = {
                    "metrics_selected": ["M16"],
                    "total_metrics": 1,
                    "iterations": 0,
                    "error": str(e),
                }

            # Save every 5 files
            if i % 5 == 0 or i == len(test_files):
                save_results(agent_id, results_data)

        # Final save
        agent_time = time.time() - agent_start
        results_data["completed_at"] = datetime.now().isoformat()
        results_data["total_time_seconds"] = round(agent_time, 1)
        results_data["total_errors"] = agent_errors
        save_results(agent_id, results_data)

        mins = int(agent_time // 60)
        secs = int(agent_time % 60)
        print(f"\n  ✅ {agent_name} done: {mins}m {secs}s ({agent_errors} errors)")

    # All done
    total_time = time.time() - total_start
    hours = int(total_time // 3600)
    mins = int((total_time % 3600) // 60)

    print(f"\n{'=' * 70}")
    print(f"  ALL DONE!")
    print(f"  Total: {hours}h {mins}m")
    print(f"  Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Results: benchmark/results/agent_*/results.json")
    print(f"  Next: python evaluate_benchmark.py")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    main()
