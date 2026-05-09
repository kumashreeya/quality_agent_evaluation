"""
=============================================================================
AGENT 8: DUAL RAG (Iterative)
=============================================================================

What this agent does:
    Analyzes Python code quality using the LLM's knowledge PLUS
    context from BOTH research papers AND coding standards/tool docs.
    ITERATIVE — after the first report, the LLM reviews and can
    request more metrics.

    This is the most comprehensive agent — both knowledge sources
    plus iteration. Tests whether maximum context improves results.

How it works:
    AUTO MODE (LLM decides which metrics to run):
        Step 1: receive     — check the code is valid Python
        Step 2: select      — LLM reads the code and picks which metrics to run
        Step 3: run         — execute the selected metric tools on the code
        Step 4: threshold   — evaluate each metric result (PASS/WARN/FAIL)
        Step 5: report      — LLM writes a quality report from the results
        Step 6: review      — LLM reviews the report. If gaps found → go to Step 3
                              with new metrics. If complete → done.
                              (Max 5 iterations, then stops regardless)

    MANUAL MODE (user decides which metrics to run):
        Step 1: receive     — check the code is valid Python
        Step 2: run         — execute the user's chosen metrics
        Step 3: threshold   — evaluate each metric result (PASS/WARN/FAIL)
        Done. No LLM involved at all. No iteration.

What makes this Agent 8:
    - Dual RAG: retrieves from BOTH papers AND guidelines before selection
    - Iterative: P3 review loop with both RAG contexts
    - The most comprehensive configuration — compared to all other agents,
      this tests whether maximum knowledge + iteration produces the best results

Files this agent needs (must be in the same folder):
    - config.py           (LLM connection + RAG search functions)
    - metrics_runner.py   (runs the 16 quality tools)
    - threshold_tool.py   (evaluates results with PASS/WARN/FAIL)
    - rag_pipeline.py     (Guidelines RAG pipeline)
    - rag_papers.py       (Papers RAG pipeline)
    - chroma_guidelines_db/ (Guidelines RAG database folder)
    - chroma_papers_db/     (Papers RAG database folder)
=============================================================================
"""

# ---------------------------------------------------------------------------
# IMPORTS — loading the tools this agent needs
# ---------------------------------------------------------------------------
# 'os' lets us work with file paths (checking if a file exists, etc.)
# 'ast' lets us check if code is valid Python without running it
# 're' lets us search text for patterns (used to extract metric IDs from LLM response)
# 'metrics_runner' is OUR file that runs the 16 quality tools
# 'threshold_tool' is OUR file that evaluates results as PASS/WARN/FAIL
# 'config' is OUR file that handles LLM connection (Hivemind or Ollama)
# ---------------------------------------------------------------------------

import os
import ast
import re

from metrics_runner import run_selected_metrics
from threshold_tool import evaluate_all, print_all_evaluations, format_threshold_results_for_prompt
from config import call_llm, search_papers_rag, search_guidelines_rag, generate_rag_query


# ===========================================================================
# AVAILABLE METRICS LIST
# ===========================================================================
# The "menu" of all 16 metrics the LLM can choose from.
# Each line describes: metric ID, what it measures, which tool runs it.
# This exact text goes into the P1 prompt so the LLM knows its options.
# ===========================================================================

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

# A simple list of all metric IDs — used to check if the LLM's response is valid
ALL_METRIC_IDS = [
    "M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8",
    "M9", "M10", "M11", "M12", "M13", "M14", "M15", "M16"
]


# ===========================================================================
# P1 PROMPT — METRIC SELECTION
# ===========================================================================
# This prompt tells the LLM: "read this code and pick which metrics to run."
#
# Agent 8 adds BOTH Papers RAG and Guidelines RAG context.
# {PAPERS_CONTEXT} and {GUIDELINES_CONTEXT} get replaced with chunks from both RAGs.
#
# The {CODE} placeholder gets replaced with the actual Python code.
# ===========================================================================

P1_PROMPT_TEMPLATE = """[CONTEXT]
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

[RETRIEVED CONTEXT — RESEARCH PAPERS]
The following context is from peer-reviewed research papers on code quality and evaluation:

{PAPERS_CONTEXT}

[RETRIEVED CONTEXT — CODING STANDARDS & TOOL DOCS]
The following context is from coding standards, tool documentation, and security guidelines:

{GUIDELINES_CONTEXT}

[AVAILABLE METRICS]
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
# P2 PROMPT — REPORT GENERATION
# ===========================================================================
# This prompt tells the LLM: "here are the metric results, write a report."
#
# Same across all 8 agents — the report is based on structured data,
# not on RAG context.
#
# {CODE} = the original Python code
# {THRESHOLD_RESULTS} = the full threshold tool output as formatted text
# ===========================================================================

P2_PROMPT_TEMPLATE = """[CONTEXT]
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
# P3 PROMPT — REVIEW (iterative agents only)
# ===========================================================================
# This prompt tells the LLM: "review the report and decide if more metrics
# should be run."
#
# Agent 5 is brain-only, so there's NO RAG context section.
# The LLM reviews based on its own knowledge of what's missing.
#
# {CODE} = the original Python code
# {CURRENT_REPORT} = the report generated by P2
# {METRICS_RUN} = comma-separated list of metrics already run
# {METRICS_NOT_RUN} = comma-separated list of metrics NOT yet run
# ===========================================================================

P3_PROMPT_TEMPLATE = """[CONTEXT]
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
 
[RETRIEVED CONTEXT — RESEARCH PAPERS]
The following research context may highlight quality dimensions or evaluation approaches not yet covered:
 
{P3_PAPERS_CONTEXT}
 
[RETRIEVED CONTEXT — CODING STANDARDS & TOOL DOCS]
The following coding standards context may highlight specific rules or best practices not yet checked:
 
{P3_GUIDELINES_CONTEXT}
 
[AVAILABLE METRICS]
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
# P3 RESPONSE PARSER — extract DONE or RUN_MORE from LLM response
# ===========================================================================
# Two-tier parsing:
#   Tier 1: Look for "DECISION:" line — extract DONE or RUN_MORE
#   Tier 2: Search for "DONE"/"STOP" or M-numbers anywhere in the text
# ===========================================================================

def parse_p3_response(response):
    """
    Extract the review decision from the LLM's P3 response.

    Args:
        response: the raw text from the LLM (string)

    Returns:
        tuple: (decision, metrics_to_run, reasoning)
            - decision: "DONE" or "RUN_MORE"
            - metrics_to_run: list of metric IDs if RUN_MORE, empty if DONE
            - reasoning: the LLM's explanation (string)
    """
    # If the response is empty, treat as DONE (can't do anything without a response)
    if not response or not response.strip():
        return "DONE", [], "Empty response — treating as complete"

    decision = None
    metrics_to_run = []
    reasoning = ""

    # Split the response into lines for scanning
    lines = response.strip().split("\n")

    # ---- TIER 1: Look for "DECISION:" line ----
    for line in lines:
        stripped = line.strip()

        # Check for DECISION line
        if stripped.upper().startswith("DECISION:"):
            decision_text = stripped.split(":", 1)[1].strip().upper()
            if "DONE" in decision_text:
                decision = "DONE"
            elif "RUN" in decision_text:
                decision = "RUN_MORE"

        # Check for METRICS line (only relevant if RUN_MORE)
        if stripped.upper().startswith("METRICS:"):
            metrics_text = stripped.split(":", 1)[1].strip()
            for part in metrics_text.split(","):
                part = part.strip().upper()
                if part in ALL_METRIC_IDS:
                    metrics_to_run.append(part)

        # Check for REASONING line
        if stripped.upper().startswith("REASONING:"):
            reasoning = stripped.split(":", 1)[1].strip()

    # If Tier 1 found a decision, we're done
    if decision:
        return decision, metrics_to_run, reasoning

    # ---- TIER 2: Search for keywords anywhere ----
    response_upper = response.upper()

    # Look for DONE/STOP/COMPLETE signals
    if any(word in response_upper for word in ["DONE", "STOP", "COMPLETE", "NO MORE", "SUFFICIENT"]):
        return "DONE", [], reasoning or "Analysis appears complete"

    # Look for metric IDs scattered in the response
    found = re.findall(r'\bM(1[0-6]|[1-9])\b', response)
    for match in found:
        metric_id = f"M{match}"
        if metric_id in ALL_METRIC_IDS and metric_id not in metrics_to_run:
            metrics_to_run.append(metric_id)

    if metrics_to_run:
        return "RUN_MORE", metrics_to_run, reasoning or "Additional metrics found in response"

    # Default: if we can't figure out what the LLM wants, stop
    return "DONE", [], "Could not parse decision — defaulting to complete"


# ===========================================================================
# STATE 1: RECEIVE — Validate that the input is Python code
# ===========================================================================
# Before doing anything, check that the code is actually valid Python.
# If someone pastes Java, plain text, or an empty string, stop immediately.
# Uses Python's built-in 'ast' module to try parsing the code.
# ===========================================================================

def receive(code):
    """
    Validate that the input is Python code.

    Args:
        code: the text the user pasted (string)

    Returns:
        dict with:
            - valid: True if it's Python, False if not
            - code: the original code (if valid)
            - error: error message (if not valid)
    """
    # Check if the code is empty or just whitespace
    if not code or not code.strip():
        return {
            "valid": False,
            "code": None,
            "error": "No code provided. Please paste Python code to analyze."
        }

    # Try to parse the code as Python using the 'ast' module
    # ast.parse() will throw an error if the code isn't valid Python syntax
    try:
        ast.parse(code)
        # If we get here, the code is valid Python
        return {
            "valid": True,
            "code": code,
            "error": None
        }
    except SyntaxError as e:
        # The code has a syntax error — it's either not Python
        # or it's Python with a typo (missing bracket, etc.)
        return {
            "valid": True,  # Still let it through — M16 will catch the syntax error
            "code": code,
            "error": f"Warning: code has syntax issues — {e}. M16 will report this."
        }
    except Exception as e:
        # Something else went wrong — probably not Python at all
        return {
            "valid": False,
            "code": None,
            "error": f"Could not parse code: {e}"
        }


# ===========================================================================
# STATE 2: SELECT METRICS — LLM picks which metrics to run
# ===========================================================================
# Builds the P1 prompt, sends it to the LLM, and extracts the metric IDs
# from the LLM's response.
#
# Uses a three-tier fallback to handle different response formats:
#   Tier 1: Look for "METRICS:" line and split by comma
#   Tier 2: Look for any comma-separated M-numbers
#   Tier 3: Regex scan for all M followed by 1-2 digits
# ===========================================================================

def select_metrics(code):
    """
    Ask the LLM which metrics to run on this code.
    Agent 8 adds BOTH Papers RAG and Guidelines RAG context to help the LLM decide.

    Args:
        code: the Python source code (string)

    Returns:
        dict with metrics, reasoning, rag_query, rag_context
    """
    # Generate RAG query from code and search BOTH RAGs
    rag_query = generate_rag_query(code)
    print(f"[RAG] Generated query: {rag_query[:80]}...")
    papers_context = search_papers_rag(rag_query)
    guidelines_context = search_guidelines_rag(rag_query)

    # Build the P1 prompt with BOTH contexts injected
    prompt = P1_PROMPT_TEMPLATE.replace("{PAPERS_CONTEXT}", papers_context)
    prompt = prompt.replace("{GUIDELINES_CONTEXT}", guidelines_context)
    prompt = prompt.replace("{CODE}", code)

    # Send the prompt to the LLM and get its response
    response = call_llm(prompt)

    # Parse the LLM's response to extract metric IDs
    metrics, reasoning = parse_p1_response(response)

    # If parsing found no valid metrics, use a safe default set
    # This happens when the LLM returns garbage or an empty response
    if not metrics:
        print("[WARNING] Could not parse metrics from LLM response. Using default set.")
        metrics = ["M16"]
        reasoning = "Default: M16 only — LLM response could not be parsed"

    return {
        "metrics": metrics,
        "reasoning": reasoning
    }


def parse_p1_response(response):
    """
    Extract metric IDs and reasoning from the LLM's P1 response.

    Uses three-tier fallback parsing:
        Tier 1: Look for "METRICS:" line
        Tier 2: Look for comma-separated M-numbers on any line
        Tier 3: Regex scan entire response for M1-M16 patterns

    Args:
        response: the raw text from the LLM (string)

    Returns:
        tuple: (list of metric IDs, reasoning string)
    """
    # If the response is empty, return nothing
    if not response or not response.strip():
        return [], ""

    metrics = []
    reasoning = ""

    # Split the response into individual lines for scanning
    lines = response.strip().split("\n")

    # ---- TIER 1: Look for a line that starts with "METRICS:" ----
    # This is the format we asked for: "METRICS: M16, M4, M5, M10"
    for line in lines:
        stripped = line.strip()

        # Check if this line starts with "METRICS:"
        if stripped.upper().startswith("METRICS:"):
            # Everything after "METRICS:" is the metric list
            metrics_text = stripped.split(":", 1)[1].strip()
            # Split by comma and clean up each part
            for part in metrics_text.split(","):
                part = part.strip().upper()
                # Check if it's a valid metric ID (M1 through M16)
                if part in ALL_METRIC_IDS:
                    metrics.append(part)

        # Check if this line starts with "REASONING:"
        if stripped.upper().startswith("REASONING:"):
            # Everything after "REASONING:" is the explanation
            reasoning = stripped.split(":", 1)[1].strip()

    # If Tier 1 found metrics, we're done
    if metrics:
        return metrics, reasoning

    # ---- TIER 2: Look for comma-separated M-numbers on any line ----
    # Handles cases where the LLM forgot the "METRICS:" label
    # but still wrote something like "M16, M4, M5, M10"
    for line in lines:
        # Look for patterns like "M1, M5, M10" or "M1,M5,M10"
        parts = line.strip().split(",")
        if len(parts) >= 2:  # at least 2 items separated by comma
            temp_metrics = []
            for part in parts:
                part = part.strip().upper()
                if part in ALL_METRIC_IDS:
                    temp_metrics.append(part)
            # If we found at least 2 valid metric IDs on this line, use them
            if len(temp_metrics) >= 2:
                metrics = temp_metrics
                break

    # If Tier 2 found metrics, we're done
    if metrics:
        return metrics, reasoning

    # ---- TIER 3: Regex scan the entire response for M-numbers ----
    # Last resort — finds metric IDs scattered anywhere in the text
    # Handles responses like "I would recommend running M5 and M10 and M16"
    found = re.findall(r'\bM(1[0-6]|[1-9])\b', response)
    for match in found:
        metric_id = f"M{match}"
        if metric_id in ALL_METRIC_IDS and metric_id not in metrics:
            metrics.append(metric_id)

    return metrics, reasoning


# ===========================================================================
# STATE 3: RUN METRICS — Execute the selected metric tools
# ===========================================================================
# Takes the list of metric IDs from the selection step
# and runs each one on the Python file.
# This calls the metric_runner.py functions — no LLM involved here.
# ===========================================================================

def run_metrics(filepath, metric_ids):
    """
    Run the selected metrics on the Python file.

    Args:
        filepath:   path to the Python file to analyze
        metric_ids: list of metric IDs to run (e.g., ["M16", "M4", "M5"])

    Returns:
        list of result dictionaries from metrics_runner.py
    """
    print(f"\n[RUN] Running {len(metric_ids)} metrics: {', '.join(metric_ids)}")

    # Call the shared metrics_runner function
    # It handles calling each tool (Radon, Pylint, Bandit, etc.)
    results = run_selected_metrics(filepath, metric_ids)

    # Count how many succeeded vs errored
    completed = sum(1 for r in results if r["status"] == "completed")
    errored = sum(1 for r in results if r["status"] == "error")
    print(f"[RUN] Completed: {completed}, Errors: {errored}")

    return results


# ===========================================================================
# STATE 4: APPLY THRESHOLDS — Evaluate each metric result
# ===========================================================================
# Takes the raw metric results and adds PASS/WARN/FAIL judgment,
# readable findings, and measure definitions.
# This calls the threshold_tool.py functions — no LLM involved here.
# ===========================================================================

def apply_thresholds(metric_results):
    """
    Evaluate all metric results with PASS/WARN/FAIL judgments.

    Args:
        metric_results: list of raw results from run_metrics()

    Returns:
        list of evaluated result dictionaries from threshold_tool.py
    """
    print(f"\n[THRESHOLD] Evaluating {len(metric_results)} metric results...")

    # Call the shared threshold_tool function
    # It adds judgment, findings, and measure to each result
    evaluated = evaluate_all(metric_results)

    # Count the judgments
    pass_count = sum(1 for r in evaluated if r.get("judgment") == "PASS")
    warn_count = sum(1 for r in evaluated if r.get("judgment") == "WARN")
    fail_count = sum(1 for r in evaluated if r.get("judgment") == "FAIL")
    print(f"[THRESHOLD] PASS: {pass_count}, WARN: {warn_count}, FAIL: {fail_count}")

    return evaluated


def generate_report(code, evaluated_results):
    """
    Ask the LLM to write a quality report based on the threshold results.

    Args:
        code:              the original Python code (string)
        evaluated_results: list of evaluated dicts from apply_thresholds()

    Returns:
        string: the quality report in markdown format
    """
    # Convert the threshold results into text the LLM can read
    results_text = format_threshold_results_for_prompt(evaluated_results)

    # Build the P2 prompt by replacing placeholders with real data
    prompt = P2_PROMPT_TEMPLATE.replace("{CODE}", code)
    prompt = prompt.replace("{THRESHOLD_RESULTS}", results_text)

    # Send to the LLM and get the report
    report = call_llm(prompt)

    # If the LLM returned nothing, create a minimal fallback report
    if not report or not report.strip():
        report = _fallback_report(evaluated_results)

    return report


def _fallback_report(evaluated_results):
    """
    Create a basic report when the LLM is unavailable (placeholder mode).
    Just lists each metric's judgment and value — no analysis.

    Args:
        evaluated_results: list of evaluated dicts

    Returns:
        string: a minimal report
    """
    lines = ["## Quality Report (Auto-generated — LLM unavailable)\n"]

    # Count judgments
    pass_count = sum(1 for r in evaluated_results if r.get("judgment") == "PASS")
    warn_count = sum(1 for r in evaluated_results if r.get("judgment") == "WARN")
    fail_count = sum(1 for r in evaluated_results if r.get("judgment") == "FAIL")

    lines.append(f"### Overall: {pass_count} PASS, {warn_count} WARN, {fail_count} FAIL\n")

    # List each metric
    for r in evaluated_results:
        mid = r.get("metric_id", "?")
        name = r.get("metric_name", "?")
        judgment = r.get("judgment", "?")
        value = r.get("value", "?")
        lines.append(f"- **{mid} {name}**: {judgment} (value: {value})")

    return "\n".join(lines)


# ===========================================================================
# MAIN PIPELINE — AUTO MODE
# ===========================================================================
# Runs the full agent pipeline:
#   receive → select_metrics → run_metrics → apply_thresholds → generate_report
#
# This is what you call when you want the LLM to decide everything.
# ===========================================================================

def run_auto(code, filepath):
    """
    Run Agent 8 in auto mode — Dual RAG + iterative review loop.

    After the first report, the LLM reviews and may request more metrics.
    New metrics are run, results are merged with old ones, and the report
    is regenerated. This repeats until the LLM says DONE or max 5 iterations.

    Args:
        code:     the Python source code (string)
        filepath: path to the saved Python file

    Returns:
        dict with all results including iteration history
    """
    print("=" * 70)
    print("  AGENT 8: Dual RAG (Iterative) — AUTO MODE")
    print("=" * 70)

    # ---- Step 1: RECEIVE — validate the code ----
    print("\n[Step 1] Validating code...")
    validation = receive(code)
    if not validation["valid"]:
        print(f"[Step 1] FAILED: {validation['error']}")
        return {"valid": False, "error": validation["error"]}
    if validation["error"]:
        print(f"[Step 1] WARNING: {validation['error']}")
    print("[Step 1] Code validated successfully.")

    # ---- Step 2: SELECT METRICS — LLM picks metrics ----
    print("\n[Step 2] LLM selecting metrics...")
    selection = select_metrics(code)
    selected = selection["metrics"]
    reasoning = selection["reasoning"]
    print(f"[Step 2] Selected: {', '.join(selected)}")

    # ---- ITERATIVE LOOP ----
    # Track all results across iterations
    all_metric_results = []       # raw results from all iterations
    all_evaluated = []            # threshold results from all iterations
    metrics_run = []              # which metrics have been run so far
    metrics_to_run = selected     # what to run this iteration
    max_iterations = 5            # safety cap
    report = ""                   # current report

    for iteration in range(1, max_iterations + 1):
        print(f"\n{'=' * 70}")
        print(f"  ITERATION {iteration} of {max_iterations}")
        print(f"{'=' * 70}")

        # ---- RUN METRICS for this iteration ----
        print(f"\n[Run] Running {len(metrics_to_run)} metrics: {', '.join(metrics_to_run)}")
        new_results = run_metrics(filepath, metrics_to_run)
        all_metric_results.extend(new_results)

        # Track which metrics have been run
        metrics_run.extend(metrics_to_run)

        # ---- APPLY THRESHOLDS to ALL results (old + new) ----
        print("\n[Threshold] Evaluating all results...")
        all_evaluated = apply_thresholds(all_metric_results)

        # ---- GENERATE REPORT with ALL results ----
        print("\n[Report] Generating full report...")
        report = generate_report(code, all_evaluated)

        # ---- REVIEW — should we run more? ----
        # Calculate which metrics haven't been run yet
        metrics_not_run = [m for m in ALL_METRIC_IDS if m not in metrics_run]

        # If all metrics have been run, no point reviewing
        if not metrics_not_run:
            print("\n[Review] All 16 metrics have been run. Analysis complete.")
            break

        # If this is the last allowed iteration, stop
        if iteration >= max_iterations:
            print(f"\n[Review] Reached max iterations ({max_iterations}). Stopping.")
            break

        # Ask the LLM to review — with BOTH RAG contexts
        print(f"\n[P3] Reviewing report (iteration {iteration})...")
        p3_query = "Python code quality " + " ".join(metrics_not_run)
        p3_papers = search_papers_rag(p3_query)
        p3_guidelines = search_guidelines_rag(p3_query)
        p3_prompt = P3_PROMPT_TEMPLATE.replace("{P3_PAPERS_CONTEXT}", p3_papers)
        p3_prompt = p3_prompt.replace("{P3_GUIDELINES_CONTEXT}", p3_guidelines)
        p3_prompt = p3_prompt.replace("{CODE}", code)
        p3_prompt = p3_prompt.replace("{CURRENT_REPORT}", report)
        p3_prompt = p3_prompt.replace("{METRICS_RUN}", ", ".join(metrics_run))
        p3_prompt = p3_prompt.replace("{METRICS_NOT_RUN}", ", ".join(metrics_not_run))

        p3_response = call_llm(p3_prompt)
        decision, new_metrics, p3_reasoning = parse_p3_response(p3_response)

        print(f"[P3] Decision: {decision}")
        print(f"[P3] Reasoning: {p3_reasoning}")

        if decision == "DONE":
            print("[P3] LLM says analysis is complete.")
            break
        elif decision == "RUN_MORE" and new_metrics:
            # Filter out any metrics that have already been run
            new_metrics = [m for m in new_metrics if m not in metrics_run]
            if not new_metrics:
                print("[P3] LLM requested metrics that were already run. Stopping.")
                break
            print(f"[P3] Running additional metrics: {', '.join(new_metrics)}")
            metrics_to_run = new_metrics
            # Loop continues to next iteration
        else:
            print("[P3] Could not determine next action. Stopping.")
            break

    # ---- Return everything ----
    return {
        "valid": True,
        "metrics_selected": metrics_run,
        "reasoning": reasoning,
        "threshold_results": all_evaluated,
        "report": report,
        "iterations": iteration,
    }


# ===========================================================================
# MAIN PIPELINE — MANUAL MODE
# ===========================================================================
# Runs only the tools — NO LLM at all.
#   receive → run_metrics → apply_thresholds → print results
#
# The user chooses which metrics to run.
# The output is the threshold tool's evaluation — no report generated.
# ===========================================================================

def run_manual(code, filepath, metric_ids):
    """
    Run Agent 8 in manual mode — user picks metrics, no LLM involved.

    Args:
        code:       the Python source code (string)
        filepath:   path to the saved Python file
        metric_ids: list of metric IDs chosen by the user (e.g., ["M16", "M4", "M5"])

    Returns:
        dict with:
            - valid: whether the code was valid Python
            - metrics_selected: which metrics the user chose
            - threshold_results: evaluated results for each metric
    """
    print("=" * 70)
    print("  AGENT 8: Dual RAG (Iterative) — MANUAL MODE")
    print("=" * 70)

    # ---- Step 1: RECEIVE — validate the code ----
    print("\n[Step 1] Validating code...")
    validation = receive(code)
    if not validation["valid"]:
        print(f"[Step 1] FAILED: {validation['error']}")
        return {"valid": False, "error": validation["error"]}
    print("[Step 1] Code validated successfully.")

    # ---- Step 2: RUN METRICS — execute the user's chosen metrics ----
    print(f"\n[Step 2] Running {len(metric_ids)} metrics: {', '.join(metric_ids)}")
    metric_results = run_metrics(filepath, metric_ids)

    # ---- Step 3: APPLY THRESHOLDS — evaluate results ----
    print("\n[Step 3] Applying thresholds...")
    evaluated = apply_thresholds(metric_results)

    # ---- Print the full results to the terminal ----
    print("\n" + "=" * 70)
    print("  RESULTS")
    print("=" * 70)
    print_all_evaluations(evaluated)

    # ---- Return everything ----
    return {
        "valid": True,
        "metrics_selected": metric_ids,
        "threshold_results": evaluated,
    }


# ===========================================================================
# INTERACTIVE MODE — Run this file directly
# ===========================================================================
# When you run "python agent_8_dual_rag_iterative.py" in the terminal,
# it walks you through the entire process step by step:
#   1. Ask you to paste Python code or give a file path
#   2. Ask you to choose Manual or Auto mode
#   3. If Manual: ask which metrics to run
#   4. Run the pipeline and show results
# ===========================================================================

def interactive():
    """
    Run Agent 8 interactively from the terminal.
    Asks for input at each step — no command line arguments needed.
    """
    print("=" * 70)
    print("  AGENT 8: Dual RAG (Iterative)")
    print("  Dual RAG · Iterative · Both knowledge sources + review loop")
    print("=" * 70)

    # ------------------------------------------------------------------
    # STEP 1: Get the Python code from the user
    # ------------------------------------------------------------------
    # Two options:
    #   (a) Type a file path to a .py file
    #   (b) Paste the code directly (end with 'END' on a new line)
    # ------------------------------------------------------------------
    print("\n[Step 1] Provide Python code to analyze.")
    print("  Option A: Type a file path (e.g., my_script.py)")
    print("  Option B: Type 'paste' to paste code directly")
    user_input = input("\n  Your choice: ").strip()

    if user_input.lower() == "paste":
        # User wants to paste code directly
        print("\n  Paste your Python code below.")
        print("  When done, type 'END' on a new line and press Enter.\n")
        lines = []
        while True:
            line = input()
            if line.strip() == "END":
                break
            lines.append(line)
        code = "\n".join(lines)

        # Save the pasted code to a temporary file
        # (some tools need a file path, not just code text)
        import tempfile
        temp_file = tempfile.NamedTemporaryFile(
            mode='w', suffix='.py', delete=False, dir='.'
        )
        temp_file.write(code)
        temp_file.close()
        filepath = temp_file.name
        print(f"\n  Code saved to temporary file: {filepath}")

    else:
        # User gave a file path
        filepath = user_input

        # Check if the file exists
        if not os.path.exists(filepath):
            print(f"\n  ERROR: File not found: {filepath}")
            return

        # Check if it's a .py file
        if not filepath.endswith(".py"):
            print(f"\n  WARNING: File does not end with .py: {filepath}")
            print("  This agent only analyzes Python files.")
            confirm = input("  Continue anyway? (y/n): ").strip().lower()
            if confirm != "y":
                return

        # Read the code from the file
        with open(filepath, "r") as f:
            code = f.read()
        print(f"\n  Loaded {len(code)} characters from {filepath}")

    # ------------------------------------------------------------------
    # STEP 2: Validate the code
    # ------------------------------------------------------------------
    print("\n[Step 2] Validating code...")
    validation = receive(code)
    if not validation["valid"]:
        print(f"  FAILED: {validation['error']}")
        return
    if validation["error"]:
        print(f"  WARNING: {validation['error']}")
    print("  Code is valid Python. ✓")

    # ------------------------------------------------------------------
    # STEP 3: Choose mode — Manual or Auto
    # ------------------------------------------------------------------
    print("\n[Step 3] Choose analysis mode:")
    print("  (M) MANUAL — you pick which metrics to run. No LLM needed.")
    print("  (A) AUTO   — LLM reads the code and picks metrics for you.")
    mode = input("\n  Your choice (M/A): ").strip().upper()

    if mode == "M":
        # ---- MANUAL MODE ----
        run_manual_interactive(code, filepath)
    elif mode == "A":
        # ---- AUTO MODE ----
        run_auto_interactive(code, filepath)
    else:
        print(f"\n  Unknown mode: {mode}. Please enter M or A.")
        return


def run_manual_interactive(code, filepath):
    """
    Manual mode — user picks metrics, no LLM at all.
    Just runs tools and shows threshold results.
    """
    print("\n" + "=" * 70)
    print("  MANUAL MODE — You pick the metrics")
    print("=" * 70)

    # Show the menu of available metrics
    print("\n  Available metrics:\n")
    print(AVAILABLE_METRICS)

    # Ask the user which metrics to run
    print("\n  Type the metric IDs you want to run, separated by commas.")
    print("  Example: M16, M1, M4, M5, M10")
    print("  Or type 'ALL' to run all 16 metrics.")
    user_input = input("\n  Metrics to run: ").strip()

    # Parse the user's input
    if user_input.upper() == "ALL":
        # Run all 16 metrics
        metric_ids = ALL_METRIC_IDS[:]
    else:
        # Split by comma and clean up each part
        metric_ids = []
        for part in user_input.split(","):
            part = part.strip().upper()
            if part in ALL_METRIC_IDS:
                metric_ids.append(part)
            elif part:
                print(f"  WARNING: '{part}' is not a valid metric ID. Skipping.")

    # Check if any valid metrics were selected
    if not metric_ids:
        print("\n  No valid metrics selected. Exiting.")
        return

    print(f"\n  Running {len(metric_ids)} metrics: {', '.join(metric_ids)}")

    # ---- RUN METRICS ----
    print("\n[Running metrics...]")
    metric_results = run_metrics(filepath, metric_ids)

    # ---- APPLY THRESHOLDS ----
    print("\n[Applying thresholds...]")
    evaluated = apply_thresholds(metric_results)

    # ---- SHOW RESULTS ----
    print("\n" + "=" * 70)
    print("  RESULTS")
    print("=" * 70)
    print_all_evaluations(evaluated)

    print("\n  Manual mode complete. No LLM was used.")


def run_auto_interactive(code, filepath):
    """
    Auto mode — Brain only + iterative review loop.
    After each report, the LLM reviews and can request more metrics.
    """
    print("\n" + "=" * 70)
    print("  AUTO MODE — Dual RAG + Iterative review loop")
    print("=" * 70)

    # ---- RAG RETRIEVAL — search BOTH RAGs ----
    print("\n[RAG] Generating search query from code...")
    rag_query = generate_rag_query(code)
    print(f"[RAG] Query: {rag_query}")

    # Search Papers RAG
    print("\n[RAG] Searching Papers RAG...")
    papers_context = search_papers_rag(rag_query)
    if papers_context and "No relevant" not in papers_context:
        print(f"[RAG] Papers: Retrieved {len(papers_context)} characters")
        print(f"[RAG] Papers preview: {papers_context[:200]}...")
    else:
        print("[RAG] No relevant papers found.")
        papers_context = ""

    # Search Guidelines RAG
    print("\n[RAG] Searching Guidelines RAG...")
    guidelines_context = search_guidelines_rag(rag_query)
    if guidelines_context and "No relevant" not in guidelines_context:
        print(f"[RAG] Guidelines: Retrieved {len(guidelines_context)} characters")
        print(f"[RAG] Guidelines preview: {guidelines_context[:200]}...")
    else:
        print("[RAG] No relevant guidelines found.")
        guidelines_context = ""

    # ---- LLM SELECTS METRICS (P1 with both RAG contexts) ----
    print("\n[P1] Asking LLM to select metrics (with Papers + Guidelines context)...")
    prompt = P1_PROMPT_TEMPLATE.replace("{PAPERS_CONTEXT}", papers_context)
    prompt = prompt.replace("{GUIDELINES_CONTEXT}", guidelines_context)
    prompt = prompt.replace("{CODE}", code)
    print(f"  Prompt length: {len(prompt)} characters")

    response = call_llm(prompt)

    if response and response.strip():
        print(f"\n  LLM response:")
        print(f"  {response[:500]}")
    else:
        print("\n  LLM returned empty response.")
        print("  Using default: M16 (compilation check only)")

    metrics, reasoning = parse_p1_response(response)

    if not metrics:
        print("  Could not parse metrics from LLM response.")
        print("  Falling back to M16 only (compilation check)")
        metrics = ["M16"]
        reasoning = "Default: M16 only — LLM failed"

    if "M16" not in metrics:
        metrics.insert(0, "M16")

    print(f"\n  Initial metrics: {', '.join(metrics)}")
    print(f"  Reasoning: {reasoning}")

    # ---- ITERATIVE LOOP ----
    all_metric_results = []       # raw results from all iterations
    all_evaluated = []            # threshold results from all iterations
    metrics_run = []              # which metrics have been run so far
    metrics_to_run = metrics      # what to run this iteration
    max_iterations = 5            # safety cap
    report = ""                   # current report

    for iteration in range(1, max_iterations + 1):
        print(f"\n{'=' * 70}")
        print(f"  ITERATION {iteration} of {max_iterations}")
        print(f"{'=' * 70}")

        # ---- RUN METRICS ----
        print(f"\n[Run] Running {len(metrics_to_run)} metrics: {', '.join(metrics_to_run)}")
        new_results = run_metrics(filepath, metrics_to_run)
        all_metric_results.extend(new_results)
        metrics_run.extend(metrics_to_run)

        # ---- APPLY THRESHOLDS to ALL results ----
        print("\n[Threshold] Evaluating all results...")
        all_evaluated = apply_thresholds(all_metric_results)

        # ---- SHOW THRESHOLD RESULTS ----
        print("\n" + "=" * 70)
        print(f"  THRESHOLD RESULTS (after iteration {iteration})")
        print("=" * 70)
        print_all_evaluations(all_evaluated)

        # ---- GENERATE REPORT (P2) with ALL results ----
        print("\n[P2] Generating full report...")
        results_text = format_threshold_results_for_prompt(all_evaluated)
        report_prompt = P2_PROMPT_TEMPLATE.replace("{CODE}", code)
        report_prompt = report_prompt.replace("{THRESHOLD_RESULTS}", results_text)
        print(f"  Report prompt length: {len(report_prompt)} characters")

        report = call_llm(report_prompt)

        if report and report.strip():
            print(f"\n  LLM generated report ({len(report)} characters):")
            print("\n" + "=" * 70)
            print(f"  QUALITY REPORT (iteration {iteration})")
            print("=" * 70)
            print(report)
        else:
            print("\n  LLM returned empty response.")
            report = _fallback_report(all_evaluated)
            print("\n" + "=" * 70)
            print(f"  QUALITY REPORT — Fallback (iteration {iteration})")
            print("=" * 70)
            print(report)

        # ---- REVIEW (P3) — should we run more? ----
        metrics_not_run = [m for m in ALL_METRIC_IDS if m not in metrics_run]

        if not metrics_not_run:
            print("\n[P3] All 16 metrics have been run. Analysis complete.")
            break

        if iteration >= max_iterations:
            print(f"\n[P3] Reached max iterations ({max_iterations}). Stopping.")
            break

        print(f"\n[P3] Reviewing report (iteration {iteration})...")
        print(f"  Metrics run: {', '.join(metrics_run)}")
        print(f"  Metrics not yet run: {', '.join(metrics_not_run)}")

        # Build P3 prompt — with BOTH RAG contexts for review
        p3_query = "Python code quality " + " ".join(metrics_not_run)
        p3_papers = search_papers_rag(p3_query)
        p3_guidelines = search_guidelines_rag(p3_query)
        p3_prompt = P3_PROMPT_TEMPLATE.replace("{P3_PAPERS_CONTEXT}", p3_papers)
        p3_prompt = p3_prompt.replace("{P3_GUIDELINES_CONTEXT}", p3_guidelines)
        p3_prompt = p3_prompt.replace("{CODE}", code)
        p3_prompt = p3_prompt.replace("{CURRENT_REPORT}", report)
        p3_prompt = p3_prompt.replace("{METRICS_RUN}", ", ".join(metrics_run))
        p3_prompt = p3_prompt.replace("{METRICS_NOT_RUN}", ", ".join(metrics_not_run))

        print(f"  P3 prompt length: {len(p3_prompt)} characters")
        p3_response = call_llm(p3_prompt)

        if p3_response and p3_response.strip():
            print(f"\n  P3 response:")
            print(f"  {p3_response[:500]}")
        else:
            print("\n  P3 returned empty response. Treating as DONE.")

        decision, new_metrics, p3_reasoning = parse_p3_response(p3_response)

        print(f"\n  Decision: {decision}")
        print(f"  Reasoning: {p3_reasoning}")

        if decision == "DONE":
            print("  LLM says analysis is complete.")
            break
        elif decision == "RUN_MORE" and new_metrics:
            # Filter out already-run metrics
            new_metrics = [m for m in new_metrics if m not in metrics_run]
            if not new_metrics:
                print("  LLM requested metrics that were already run. Stopping.")
                break
            print(f"  Running additional metrics next iteration: {', '.join(new_metrics)}")
            metrics_to_run = new_metrics
        else:
            print("  Could not determine next action. Stopping.")
            break

    print(f"\n  Auto mode complete. Total iterations: {iteration}")
    print(f"  Total metrics run: {len(metrics_run)} ({', '.join(metrics_run)})")

# ===========================================================================
# ENTRY POINT — what happens when you run "python agent_8_dual_rag_iterative.py"
# ===========================================================================

if __name__ == "__main__":
    interactive()
