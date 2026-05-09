"""
=============================================================================
AGENT 4: DUAL RAG (Single-Pass)
=============================================================================

What this agent does:
    Analyzes Python code quality using the LLM's knowledge PLUS
    context from BOTH research papers AND coding standards/tool docs.

    Before the LLM selects metrics, this agent searches two RAG databases:
        1. Papers RAG — 24 peer-reviewed papers about code quality
        2. Guidelines RAG — 32 documents (PEP standards, OWASP, tool docs)
    Both sets of context are injected into the prompt together.

How it works:
    AUTO MODE (LLM decides which metrics to run):
        Step 1: receive     — check the code is valid Python
        Step 2: retrieve    — search BOTH RAGs for relevant context
        Step 3: select      — LLM reads code + both contexts, picks metrics
        Step 4: run         — execute the selected metric tools on the code
        Step 5: threshold   — evaluate each metric result (PASS/WARN/FAIL)
        Step 6: report      — LLM writes a quality report from the results
        Done.

    MANUAL MODE (user decides which metrics to run):
        Step 1: receive     — check the code is valid Python
        Step 2: run         — execute the user's chosen metrics
        Step 3: threshold   — evaluate each metric result (PASS/WARN/FAIL)
        Done. No LLM involved at all. No RAG involved.

What makes this Agent 4:
    - Dual RAG: retrieves from BOTH papers AND guidelines before selection
    - Single-pass: no review loop, runs once and stops
    - Compared to Agents 2 and 3, this tests whether combining both
      knowledge sources improves metric selection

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
# 'config' is OUR file that handles LLM connection AND RAG search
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
# P1 PROMPT — METRIC SELECTION (with Dual RAG context)
# ===========================================================================
# This prompt tells the LLM: "read this code and pick which metrics to run."
#
# Agent 4 adds BOTH Papers RAG and Guidelines RAG context.
# The LLM gets research findings AND coding standards to inform its decisions.
#
# {PAPERS_CONTEXT} gets replaced with research paper chunks
# {GUIDELINES_CONTEXT} gets replaced with coding standards/tool doc chunks
# {CODE} gets replaced with the actual Python code.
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
The following context was retrieved from peer-reviewed research papers on code quality and evaluation:

{PAPERS_CONTEXT}

[RETRIEVED CONTEXT — CODING STANDARDS AND TOOL DOCUMENTATION]
The following context was retrieved from coding standards (PEP 8, PEP 257, OWASP) and tool documentation:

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
    Agent 4 searches BOTH Papers RAG and Guidelines RAG for context.

    Steps:
        1. Generate a search query from the code (extract imports, function names)
        2. Search Papers RAG for relevant research chunks
        3. Search Guidelines RAG for relevant standards/tool doc chunks
        4. Inject BOTH sets of chunks into the P1 prompt
        5. Send to the LLM and parse the response

    Args:
        code: the Python source code (string)

    Returns:
        dict with:
            - metrics: list of metric IDs (e.g., ["M16", "M4", "M5"])
            - reasoning: the LLM's explanation (string)
            - rag_query: the query sent to both RAGs (string)
            - papers_context: context retrieved from Papers RAG (string)
            - guidelines_context: context retrieved from Guidelines RAG (string)
    """
    # Step 1: Generate a search query from the code
    rag_query = generate_rag_query(code)
    print(f"[RAG] Generated query: {rag_query[:80]}...")

    # Step 2: Search Papers RAG for relevant research chunks
    papers_context = search_papers_rag(rag_query)

    # Step 3: Search Guidelines RAG for relevant standards/tool doc chunks
    guidelines_context = search_guidelines_rag(rag_query)

    # Step 4: Build the P1 prompt with BOTH contexts injected
    prompt = P1_PROMPT_TEMPLATE.replace("{PAPERS_CONTEXT}", papers_context)
    prompt = prompt.replace("{GUIDELINES_CONTEXT}", guidelines_context)
    prompt = prompt.replace("{CODE}", code)

    # Step 5: Send the prompt to the LLM and get its response
    response = call_llm(prompt)

    # Parse the LLM's response to extract metric IDs
    metrics, reasoning = parse_p1_response(response)

    # If parsing found no valid metrics, use a safe default set
    if not metrics:
        print("[WARNING] Could not parse metrics from LLM response. Using default set.")
        metrics = ["M16"]
        reasoning = "Default: M16 only — LLM response could not be parsed"

    return {
        "metrics": metrics,
        "reasoning": reasoning,
        "rag_query": rag_query,
        "papers_context": papers_context,
        "guidelines_context": guidelines_context,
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
    Run Agent 4 in auto mode — Dual RAG + LLM selects metrics and writes report.

    Args:
        code:     the Python source code (string)
        filepath: path to the saved Python file (for tools that need a file path)

    Returns:
        dict with all results including RAG context
    """
    print("=" * 70)
    print("  AGENT 4: Dual RAG (Single-Pass) — AUTO MODE")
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

    # ---- Step 2: RETRIEVE + SELECT METRICS — RAG search then LLM picks ----
    print("\n[Step 2] Searching both RAGs + LLM selecting metrics...")
    selection = select_metrics(code)
    selected = selection["metrics"]
    reasoning = selection["reasoning"]
    print(f"[Step 2] Selected: {', '.join(selected)}")
    print(f"[Step 2] Reasoning: {reasoning}")

    # ---- Step 3: RUN METRICS — execute the tools ----
    print("\n[Step 3] Running metrics...")
    metric_results = run_metrics(filepath, selected)

    # ---- Step 4: APPLY THRESHOLDS — evaluate results ----
    print("\n[Step 4] Applying thresholds...")
    evaluated = apply_thresholds(metric_results)

    # ---- Step 5: GENERATE REPORT — LLM writes the report ----
    print("\n[Step 5] Generating report...")
    report = generate_report(code, evaluated)
    print("[Step 5] Report generated.")

    # ---- Return everything ----
    return {
        "valid": True,
        "metrics_selected": selected,
        "reasoning": reasoning,
        "rag_query": selection.get("rag_query", ""),
        "rag_context": selection.get("rag_context", ""),
        "threshold_results": evaluated,
        "report": report,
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
    Run Agent 4 in manual mode — user picks metrics, no LLM involved.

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
    print("  AGENT 4: Dual RAG (Single-Pass) — MANUAL MODE")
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
# When you run "python agent_1_brain.py" in the terminal,
# it walks you through the entire process step by step:
#   1. Ask you to paste Python code or give a file path
#   2. Ask you to choose Manual or Auto mode
#   3. If Manual: ask which metrics to run
#   4. Run the pipeline and show results
# ===========================================================================

def interactive():
    """
    Run Agent 4 interactively from the terminal.
    Asks for input at each step — no command line arguments needed.
    """
    print("=" * 70)
    print("  AGENT 4: Dual RAG (Single-Pass)")
    print("  Dual RAG · No iteration · Both knowledge sources")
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

    print("\n  Manual mode complete. No LLM or RAG was used.")


def run_auto_interactive(code, filepath):
    """
    Auto mode — Dual RAG (Papers + Guidelines) + LLM picks metrics and writes a report.
    """
    print("\n" + "=" * 70)
    print("  AUTO MODE — Dual RAG + LLM selects metrics and generates report")
    print("=" * 70)

    # ---- RAG RETRIEVAL — search BOTH RAGs ----
    print("\n[RAG] Generating search query from code...")

    # Extract key terms from the code to build a search query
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

    # ---- LLM SELECTS METRICS (P1 with dual RAG context) ----
    print("\n[P1] Asking LLM to select metrics (with Papers + Guidelines context)...")

    # Build the P1 prompt with BOTH contexts injected
    prompt = P1_PROMPT_TEMPLATE.replace("{PAPERS_CONTEXT}", papers_context)
    prompt = prompt.replace("{GUIDELINES_CONTEXT}", guidelines_context)
    prompt = prompt.replace("{CODE}", code)

    # Show the user what we're sending to the LLM
    print(f"  Prompt length: {len(prompt)} characters")

    # Send to LLM
    response = call_llm(prompt)

    # Show what the LLM returned
    if response and response.strip():
        print(f"\n  LLM response:")
        print(f"  {response[:500]}")
        if len(response) > 500:
            print(f"  ... ({len(response)} total characters)")
    else:
        print("\n  LLM returned empty response.")
        print("  Using default: M16 (compilation check only)")

    # Parse the LLM's response to extract metric IDs
    metrics, reasoning = parse_p1_response(response)

    # If parsing found no valid metrics, use defaults
    if not metrics:
        print("  Could not parse metrics from LLM response.")
        print("  Falling back to M16 only (compilation check)")
        metrics = ["M16"]
        reasoning = "Default: M16 only — LLM failed"

    # M16 is always included in auto mode (compilation check must always run)
    if "M16" not in metrics:
        metrics.insert(0, "M16")

    print(f"\n  Selected metrics: {', '.join(metrics)}")
    print(f"  Reasoning: {reasoning}")

    # ---- RUN METRICS ----
    print("\n[Running metrics...]")
    metric_results = run_metrics(filepath, metrics)

    # ---- APPLY THRESHOLDS ----
    print("\n[Applying thresholds...]")
    evaluated = apply_thresholds(metric_results)

    # ---- SHOW THRESHOLD RESULTS ----
    print("\n" + "=" * 70)
    print("  THRESHOLD RESULTS")
    print("=" * 70)
    print_all_evaluations(evaluated)

    # ---- GENERATE REPORT (P2) ----
    print("\n" + "=" * 70)
    print("[P2] Asking LLM to write quality report...")
    print("=" * 70)

    # Convert threshold results into text the LLM can read
    results_text = format_threshold_results_for_prompt(evaluated)

    # Build the P2 prompt
    report_prompt = P2_PROMPT_TEMPLATE.replace("{CODE}", code)
    report_prompt = report_prompt.replace("{THRESHOLD_RESULTS}", results_text)

    print(f"  Report prompt length: {len(report_prompt)} characters")

    # Send to LLM
    report = call_llm(report_prompt)

    # Show the report
    if report and report.strip():
        print(f"\n  LLM generated report ({len(report)} characters):")
        print("\n" + "=" * 70)
        print("  QUALITY REPORT")
        print("=" * 70)
        print(report)
    else:
        print("\n  LLM returned empty response.")
        print("  Generating fallback report from threshold results...")
        report = _fallback_report(evaluated)
        print("\n" + "=" * 70)
        print("  QUALITY REPORT (Fallback — LLM unavailable)")
        print("=" * 70)
        print(report)

    print("\n  Auto mode complete.")


# ===========================================================================
# ENTRY POINT — what happens when you run "python agent_4_dual_rag.py"
# ===========================================================================

if __name__ == "__main__":
    interactive()
