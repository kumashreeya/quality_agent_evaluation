"""
=============================================================================
METRIC RUNNERS — 16 quality metrics for Python code analysis
=============================================================================

What this file does:
    Each function in this file runs ONE quality tool on a Python file.
    It returns a dictionary (a structured result) with:
        - metric_id:   e.g. "M1"
        - metric_name: e.g. "Cyclomatic Complexity"
        - tool:        e.g. "Radon"
        - status:      "completed" or "error"
        - raw_output:  whatever the tool returned
        - value:       the main number or result extracted from the output
        - details:     any extra info (per-function breakdown, findings list, etc.)

    There are NO thresholds here. These runners just collect raw data.
    A separate threshold tool decides pass/warn/fail later.

Why it's built this way:
    Separating "run the tool" from "judge the result" keeps things clean.
    You can change thresholds without touching the runners,
    and you can reuse runners across all 8 agent variants.

Tools used (9 unique Python-native tools):
    Radon        → M1 (cyclomatic complexity), M3 (maintainability index)
    Complexipy   → M2 (cognitive complexity)
    Pylint       → M4 (aggregate score), M7 (code duplication)
    Ruff         → M5 (PEP 8 style), M15 (bug-prone patterns)
    Vulture      → M6 (dead code)
    Mypy         → M8 (type errors)
    Interrogate  → M9 (docstring coverage)
    Bandit       → M10 (security findings)
    Semgrep      → M11 (security patterns), M12 (OWASP Top 10 hits)
    detect-secrets → M13 (hardcoded secrets)
    pip-audit    → M14 (dependency CVEs)
    py_compile   → M16 (compilation check)
=============================================================================
"""

import subprocess
import json
import os
import re
import tempfile


# ---------------------------------------------------------------------------
# Helper: run a shell command and capture the output
# ---------------------------------------------------------------------------
# Every metric runner needs to call an external tool (like Radon or Bandit).
# This helper handles that so we don't repeat the same code 16 times.
# It runs the command, captures what the tool prints, and returns it.
# If the tool crashes or isn't installed, it catches the error gracefully.
# ---------------------------------------------------------------------------

def _run_command(command, timeout=60):
    """
    Run a shell command and return its output.

    Args:
        command: list of strings, e.g. ["radon", "cc", "file.py", "-j", "-a"]
        timeout: max seconds to wait before killing the process (default: 60)

    Returns:
        dict with:
            - returncode: 0 means success, non-zero means the tool found issues or crashed
            - stdout: what the tool printed as output
            - stderr: what the tool printed as errors/warnings
    """
    try:
        result = subprocess.run(
            command,
            capture_output=True,     # grab both stdout and stderr
            text=True,               # return strings, not raw bytes
            timeout=timeout          # don't hang forever if a tool freezes
        )
        return {
            "returncode": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip()
        }
    except subprocess.TimeoutExpired:
        return {
            "returncode": -1,
            "stdout": "",
            "stderr": f"Command timed out after {timeout} seconds"
        }
    except FileNotFoundError:
        # This happens when the tool isn't installed
        tool_name = command[0] if command else "unknown"
        return {
            "returncode": -1,
            "stdout": "",
            "stderr": f"Tool '{tool_name}' is not installed"
        }


# ===========================================================================
# COMPLEXITY METRICS (M1, M2, M3)
# ===========================================================================
# These measure how complicated the code is.
# Simpler code is easier to understand, test, and maintain.
# ===========================================================================


def run_m01_cyclomatic_complexity(filepath):
    """
    M1: Cyclomatic Complexity — measures the number of independent paths
    through the code. More paths = more complex = harder to test.

    Tool:    Radon
    Command: radon cc <file> -j (JSON per-function) + radon cc <file> -a (average)
    Output:  JSON with per-function complexity scores and letter ranks (A-F)
             A (1-5) is simplest, F (41+) is most complex
             The -a flag makes Radon compute and print the average itself.
    """
    # Run 1: Get per-function JSON breakdown
    result_json = _run_command(["radon", "cc", filepath, "-j"])

    if result_json["returncode"] == -1:
        return {
            "metric_id": "M1",
            "metric_name": "Cyclomatic Complexity",
            "tool": "Radon",
            "status": "error",
            "raw_output": result_json["stderr"],
            "value": None,
            "details": None
        }

    # Run 2: Get Radon's own average (text mode with -a flag)
    # Radon prints: "Average complexity: A (2.3333333333333335)"
    result_avg = _run_command(["radon", "cc", filepath, "-a"])

    # Parse JSON per-function data from Run 1
    try:
        parsed = json.loads(result_json["stdout"])
    except json.JSONDecodeError:
        parsed = {}

    # Extract per-function complexity breakdown
    # Each entry has: name, type (function/method/class), complexity, rank, lineno
    functions = []
    for filename, blocks in parsed.items():
        for block in blocks:
            functions.append({
                "name": block.get("name", "unknown"),
                "type": block.get("type", "unknown"),       # "function", "method", or "class"
                "complexity": block.get("complexity", 0),    # the numeric score
                "rank": block.get("rank", "?"),              # letter grade A-F
                "line": block.get("lineno", 0),              # where it starts in the file
                "endline": block.get("endline", 0),          # where it ends in the file
                "col_offset": block.get("col_offset", 0),    # column position (0 = top-level)
                "closures": block.get("closures", []),        # nested functions defined inside
                "classname": block.get("classname", None)     # parent class name if method
            })

    # Parse Radon's own average from Run 2 (tool-native, not self-computed)
    # Line format: "Average complexity: A (2.3333333333333335)"
    avg_complexity = None
    avg_rank = None
    avg_output = result_avg["stdout"] + result_avg["stderr"]
    avg_match = re.search(r"Average complexity:\s*([A-F])\s*\(([\d.]+)\)", avg_output)
    if avg_match:
        avg_rank = avg_match.group(1)
        avg_complexity = float(avg_match.group(2))

    return {
        "metric_id": "M1",
        "metric_name": "Cyclomatic Complexity",
        "tool": "Radon",
        "status": "completed",
        "raw_output": result_json["stdout"],
        "value": round(avg_complexity, 2) if avg_complexity is not None else None,
        "details": {
            "functions": functions,             # per-function breakdown
            "total_functions": len(functions),
            "average_rank": avg_rank            # Radon's own average rank (A-F)
        }
    }


def run_m02_cognitive_complexity(filepath):
    """
    M2: Cognitive Complexity — measures how hard the code is for a HUMAN
    to understand. Unlike cyclomatic complexity, it penalizes deeply
    nested code more heavily (because nested code is harder to read).

    Tool:    Complexipy (Python API)
    Method:  complexipy.file_complexity(filepath)
    Output:  Per-function cognitive complexity scores
             Default threshold is 15 per function

    NOTE:    We use the Python API instead of the CLI because the CLI
             depends on specific versions of typer/click that may conflict.
             The Python API calls the same Rust core and is more reliable.
    """
    try:
        from complexipy import file_complexity
    except ImportError:
        return {
            "metric_id": "M2",
            "metric_name": "Cognitive Complexity",
            "tool": "Complexipy",
            "status": "error",
            "raw_output": "complexipy is not installed (pip install complexipy)",
            "value": None,
            "details": None
        }

    try:
        # Call the Rust-based complexity analyzer through Python
        result = file_complexity(filepath)

        # Extract per-function breakdown
        functions = []
        for func in result.functions:
            functions.append({
                "name": func.name,
                "complexity": func.complexity,
                "line_start": func.line_start,
                "line_end": func.line_end
            })

        return {
            "metric_id": "M2",
            "metric_name": "Cognitive Complexity",
            "tool": "Complexipy",
            "status": "completed",
            "raw_output": f"Total file complexity: {result.complexity}",
            "value": result.complexity,             # total cognitive complexity of the file
            "details": {
                "functions": functions,             # per-function breakdown
                "total_functions": len(functions)
            }
        }

    except Exception as e:
        return {
            "metric_id": "M2",
            "metric_name": "Cognitive Complexity",
            "tool": "Complexipy",
            "status": "error",
            "raw_output": str(e),
            "value": None,
            "details": None
        }


def run_m03_maintainability_index(filepath):
    """
    M3: Maintainability Index — a composite score that combines complexity,
    lines of code, and comment density into a single number.
    Higher is better. Radon ranks it as A (best), B, or C (worst).

    Tool:    Radon
    Command: radon mi <file> -j
    Output:  JSON with per-file maintainability index and letter rank
             A (100-20) = good, B (19-10) = moderate, C (9-0) = poor
    """
    result = _run_command(["radon", "mi", filepath, "-j"])

    if result["returncode"] == -1:
        return {
            "metric_id": "M3",
            "metric_name": "Maintainability Index",
            "tool": "Radon",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    # Radon MI outputs JSON: {"filename.py": {"mi": 65.2, "rank": "A"}}
    try:
        parsed = json.loads(result["stdout"])
    except json.JSONDecodeError:
        parsed = {}

    # Extract the MI score and rank for our file
    mi_score = None
    mi_rank = None
    for filename, data in parsed.items():
        if isinstance(data, dict):
            mi_score = data.get("mi", None)
            mi_rank = data.get("rank", None)

    return {
        "metric_id": "M3",
        "metric_name": "Maintainability Index",
        "tool": "Radon",
        "status": "completed",
        "raw_output": result["stdout"],
        "value": round(mi_score, 2) if mi_score is not None else None,
        "details": {
            "rank": mi_rank          # "A", "B", or "C"
        }
    }


# ===========================================================================
# CODE QUALITY METRICS (M4, M5, M6, M7, M8, M9)
# ===========================================================================
# These check whether the code follows good practices:
# consistent style, no unused code, proper types, documentation, etc.
# ===========================================================================


def run_m04_pylint_score(filepath):
    """
    M4: Pylint Aggregate Score — rates overall code quality on a 0-10 scale.
    Pylint checks for errors, warnings, style issues, and refactoring hints.
    It combines ALL of those into a single score using a formula.

    Tool:    Pylint
    Command: pylint <file> --output-format=json2
    Output:  JSON with findings AND a statistics section containing the score
             Score formula: max(0, 10.0 - ((5*error + warning + refactor + convention) / statement) * 10)
    """
    result = _run_command(["pylint", filepath, "--output-format=json2"])

    if result["returncode"] == -1:
        return {
            "metric_id": "M4",
            "metric_name": "Pylint Aggregate Score",
            "tool": "Pylint",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    # Parse JSON2 output — includes both findings and statistics with the score
    try:
        parsed = json.loads(result["stdout"]) if result["stdout"] else {}
    except json.JSONDecodeError:
        parsed = {}

    # json2 format has "messages" (list of findings) and "statistics" (with score)
    findings = parsed.get("messages", [])
    statistics = parsed.get("statistics", {})
    score = statistics.get("score", None)

    # Count findings by type (how many errors, warnings, etc.)
    category_counts = statistics.get("messageTypeCount", {})
    if not category_counts:
        # Fallback: count from findings list
        for finding in findings:
            msg_type = finding.get("type", "unknown")
            category_counts[msg_type] = category_counts.get(msg_type, 0) + 1

    return {
        "metric_id": "M4",
        "metric_name": "Pylint Aggregate Score",
        "tool": "Pylint",
        "status": "completed",
        "raw_output": result["stdout"],
        "value": score,                              # the 0-10 score
        "details": {
            "total_findings": len(findings),
            "by_category": category_counts,          # e.g. {"error": 2, "convention": 5}
            "findings": findings                     # full list of findings
        }
    }


def run_m05_style_violations(filepath):
    """
    M5: Style Violations (PEP 8) — checks if the code follows Python's
    official style guide. Consistent style makes code easier to read
    and reduces friction when working in teams.

    Tool:    Ruff (reimplements pycodestyle)
    Command: ruff check <file> --select=E,W --output-format=json (details)
             ruff check <file> --select=E,W --output-format=json --statistics (native counts)
    Output:  JSON array of violations + per-code native counts from --statistics
             E = pycodestyle errors, W = pycodestyle warnings
    """
    # Run 1: Get detailed findings (JSON array with line numbers, codes, messages)
    result_detail = _run_command([
        "ruff", "check", filepath,
        "--select=E,W",
        "--output-format=json"
    ])

    if result_detail["returncode"] == -1:
        return {
            "metric_id": "M5",
            "metric_name": "Style Violations (PEP 8)",
            "tool": "Ruff",
            "status": "error",
            "raw_output": result_detail["stderr"],
            "value": None,
            "details": None
        }

    # Parse detailed findings
    try:
        violations = json.loads(result_detail["stdout"]) if result_detail["stdout"] else []
    except json.JSONDecodeError:
        violations = []

    # Run 2: Get Ruff's native per-code counts via --statistics
    # Output: [{"code":"E702","name":"...","count":2}, ...]
    result_stats = _run_command([
        "ruff", "check", filepath,
        "--select=E,W",
        "--output-format=json",
        "--statistics"
    ])

    # Parse native counts from --statistics
    stats_by_code = {}
    total_from_tool = 0
    try:
        stats = json.loads(result_stats["stdout"]) if result_stats["stdout"] else []
        for entry in stats:
            code = entry.get("code", "?")
            count = entry.get("count", 0)
            stats_by_code[code] = {
                "count": count,
                "name": entry.get("name", ""),              # human-readable rule name
                "fixable": entry.get("fixable", False),     # can Ruff auto-fix this?
                "fixable_count": entry.get("fixable_count", 0)  # how many are auto-fixable
            }
            total_from_tool += count
    except json.JSONDecodeError:
        total_from_tool = len(violations)  # fallback to counting

    return {
        "metric_id": "M5",
        "metric_name": "Style Violations (PEP 8)",
        "tool": "Ruff",
        "status": "completed",
        "raw_output": result_detail["stdout"],
        "value": total_from_tool,                        # tool-native total from --statistics
        "details": {
            "violations": violations,                    # full list with line numbers and codes
            "by_code": stats_by_code                     # tool-native per-code counts
        }
    }


def run_m06_dead_code(filepath):
    """
    M6: Dead Code — finds code that exists but is never used:
    unused imports, functions nobody calls, variables nobody reads.
    Dead code adds clutter and confusion without any benefit.

    Tool:    Vulture
    Command: vulture <file>
    Output:  Text lines listing unused code items with confidence percentages
             Example: "file.py:10: unused function 'helper' (60% confidence)"
    """
    result = _run_command(["vulture", filepath])

    if result["returncode"] == -1:
        return {
            "metric_id": "M6",
            "metric_name": "Dead Code",
            "tool": "Vulture",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    # Parse Vulture's text output line by line
    # Each line looks like: "file.py:10: unused function 'helper' (60% confidence)"
    unused_items = []
    if result["stdout"]:
        for line in result["stdout"].split("\n"):
            if line.strip():
                unused_items.append(line.strip())

    return {
        "metric_id": "M6",
        "metric_name": "Dead Code",
        "tool": "Vulture",
        "status": "completed",
        "raw_output": result["stdout"],
        "value": len(unused_items),                  # count of unused code items
        "details": {
            "unused_items": unused_items             # list of each finding as a string
        }
    }


def run_m07_code_duplication(filepath):
    """
    M7: Code Duplication — detects copy-pasted code blocks.
    Duplicated code means fixing a bug in one place doesn't fix it
    everywhere, leading to inconsistencies and maintenance headaches.

    Tool:    Pylint (R0801 duplicate-code checker)
    Command: pylint --disable=all --enable=R0801 <file> --output-format=json2
    Output:  JSON2 with messages list + statistics.messageTypeCount (tool-native counts)
             --min-similarity-lines controls minimum block size (default: 4 lines)
    """
    result = _run_command([
        "pylint",
        "--disable=all",                # turn off all checks first
        "--enable=R0801",               # then turn on ONLY the duplicate-code checker
        filepath,
        "--output-format=json2"         # json2 includes statistics with native counts
    ])

    if result["returncode"] == -1:
        return {
            "metric_id": "M7",
            "metric_name": "Code Duplication",
            "tool": "Pylint (R0801)",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    # Parse JSON2 output — includes messages and statistics
    try:
        parsed = json.loads(result["stdout"]) if result["stdout"] else {}
    except json.JSONDecodeError:
        parsed = {}

    # Get findings from messages list
    messages = parsed.get("messages", [])
    duplicates = [m for m in messages if m.get("message-id") == "R0801"]

    # Get tool-native count from statistics
    statistics = parsed.get("statistics", {})
    type_counts = statistics.get("messageTypeCount", {})
    # R0801 is a "refactor" category message
    native_count = type_counts.get("refactor", 0)

    return {
        "metric_id": "M7",
        "metric_name": "Code Duplication",
        "tool": "Pylint (R0801)",
        "status": "completed",
        "raw_output": result["stdout"],
        "value": native_count,                           # tool-native count from statistics
        "details": {
            "findings": duplicates,                      # full findings with details
            "statistics": type_counts                    # full Pylint category counts
        }
    }


def run_m08_type_errors(filepath):
    """
    M8: Type Errors — checks if the code uses types correctly.
    Python is dynamically typed, but type hints (PEP 484) let tools
    catch mistakes like passing a string where a number is expected.

    Tool:    Mypy
    Command: mypy <file> --ignore-missing-imports
    Output:  Text lines listing type errors + summary line at the end
             Summary format: "Found N errors in M files (checked K source files)"
             Exit 0 = no errors, Exit 1 = errors found
             --ignore-missing-imports avoids false alarms from uninstalled libraries
    """
    result = _run_command(["mypy", filepath, "--ignore-missing-imports"])

    if result["returncode"] == -1:
        return {
            "metric_id": "M8",
            "metric_name": "Type Errors",
            "tool": "Mypy",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    # Collect ALL output lines categorized — errors, warnings, and notes
    errors = []
    warnings = []
    notes = []
    if result["stdout"]:
        for line in result["stdout"].split("\n"):
            stripped = line.strip()
            if ": error:" in stripped:
                errors.append(stripped)
            elif ": warning:" in stripped:
                warnings.append(stripped)
            elif ": note:" in stripped:
                notes.append(stripped)

    # Parse Mypy's own summary line for the tool-native error count
    # Format: "Found 2 errors in 1 file (checked 1 source file)"
    # or: "Success: no issues found in 1 source file"
    native_count = 0
    output_text = result["stdout"] + result["stderr"]
    count_match = re.search(r"Found (\d+) error", output_text)
    if count_match:
        native_count = int(count_match.group(1))
    elif "Success: no issues found" in output_text:
        native_count = 0

    return {
        "metric_id": "M8",
        "metric_name": "Type Errors",
        "tool": "Mypy",
        "status": "completed",
        "raw_output": result["stdout"],
        "value": native_count,                           # tool-native count from Mypy summary
        "details": {
            "errors": errors,                            # list of error lines
            "warnings": warnings,                        # list of warning lines
            "notes": notes                               # list of note lines (hints/suggestions)
        }
    }


def run_m09_docstring_coverage(filepath):
    """
    M9: Docstring Coverage — measures what percentage of public functions,
    classes, and methods have documentation strings (docstrings).
    Code without docstrings is harder for others to understand and use.

    Tool:    Interrogate
    Command: interrogate -v <file>
    Output:  Text output showing per-entity coverage and a total percentage
             Default --fail-under is 80%
    """
    result = _run_command(["interrogate", "-vv", filepath])

    if result["returncode"] == -1:
        return {
            "metric_id": "M9",
            "metric_name": "Docstring Coverage",
            "tool": "Interrogate",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    # Extract the coverage percentage from output
    # Interrogate prints something like: "RESULT: PASSED (100.0% documented)"
    # or "RESULT: FAILED (minimum: 80.0%, actual: 45.0%)"
    coverage = None
    output_text = result["stdout"] + result["stderr"]
    coverage_match = re.search(r"([\d.]+)%\s*documented", output_text)
    if not coverage_match:
        coverage_match = re.search(r"actual:\s*([\d.]+)%", output_text)
    if coverage_match:
        coverage = float(coverage_match.group(1))

    # Extract total, miss, cover counts from the summary table
    # Format: | test_bad_code.py | 19 | 18 | 1 | 5% |
    total_entities = None
    missing_count = None
    covered_count = None
    total_match = re.search(r"TOTAL\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)", output_text)
    if total_match:
        total_entities = int(total_match.group(1))
        missing_count = int(total_match.group(2))
        covered_count = int(total_match.group(3))

    # Extract individual missing/covered items from double-verbose output
    # Lines like: "unused_helper (L16)                    |                  MISSED"
    # or: "test_bad_code.py (module)                     |                 COVERED"
    missing_items = []
    covered_items = []
    for line in output_text.split("\n"):
        stripped = line.strip()
        if "MISSED" in stripped:
            missing_items.append(stripped)
        elif "COVERED" in stripped and "Cover" not in stripped and "coverage" not in stripped.lower():
            covered_items.append(stripped)

    # Extract the tool's own verdict (PASSED/FAILED)
    tool_verdict = None
    if "RESULT: PASSED" in output_text:
        tool_verdict = "PASSED"
    elif "RESULT: FAILED" in output_text:
        tool_verdict = "FAILED"

    return {
        "metric_id": "M9",
        "metric_name": "Docstring Coverage",
        "tool": "Interrogate",
        "status": "completed",
        "raw_output": result["stdout"],
        "value": coverage,                           # percentage of documented entities
        "details": {
            "total_entities": total_entities,         # how many things should have docstrings
            "missing_count": missing_count,           # how many are missing
            "covered_count": covered_count,           # how many have docstrings
            "missing_items": missing_items,           # specific items missing docstrings
            "covered_items": covered_items,           # specific items with docstrings
            "tool_verdict": tool_verdict,             # Interrogate's own PASSED/FAILED
            "full_output": output_text                # complete verbose output
        }
    }


# ===========================================================================
# SECURITY METRICS (M10, M11, M12, M13, M14)
# ===========================================================================
# These detect vulnerabilities, insecure patterns, and known risks.
# Security issues can lead to data breaches, unauthorized access,
# or system compromise if not caught early.
# ===========================================================================


def run_m10_bandit_security(filepath):
    """
    M10: Bandit Security Findings — scans for common security issues
    in Python code like unsafe function calls, hardcoded passwords,
    SQL injection risks, and insecure deserialization.

    Tool:    Bandit
    Command: bandit -r <file> -f json -q
    Output:  JSON with:
             - "results": list of findings with severity and confidence per finding
             - "metrics._totals": tool-native severity counts (SEVERITY.HIGH, etc.)
             -r = recursive, -f = format, -q = quiet (no progress bar)
    """
    result = _run_command(["bandit", "-r", filepath, "-f", "json", "-q"])

    if result["returncode"] == -1:
        return {
            "metric_id": "M10",
            "metric_name": "Bandit Security Findings",
            "tool": "Bandit",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    # Parse Bandit's JSON output
    try:
        parsed = json.loads(result["stdout"]) if result["stdout"] else {}
    except json.JSONDecodeError:
        parsed = {}

    results_list = parsed.get("results", [])

    # Use Bandit's own metrics._totals for severity counts (tool-native)
    # Structure: {"_totals": {"SEVERITY.HIGH": 3, "SEVERITY.MEDIUM": 2, "SEVERITY.LOW": 4,
    #             "CONFIDENCE.HIGH": 7, "CONFIDENCE.MEDIUM": 1, "CONFIDENCE.LOW": 1}}
    metrics = parsed.get("metrics", {})
    totals = metrics.get("_totals", {})

    severity_counts = {
        "HIGH": totals.get("SEVERITY.HIGH", 0),
        "MEDIUM": totals.get("SEVERITY.MEDIUM", 0),
        "LOW": totals.get("SEVERITY.LOW", 0)
    }
    confidence_counts = {
        "HIGH": totals.get("CONFIDENCE.HIGH", 0),
        "MEDIUM": totals.get("CONFIDENCE.MEDIUM", 0),
        "LOW": totals.get("CONFIDENCE.LOW", 0)
    }

    # Total findings = sum of severity counts (tool-native)
    total_findings = severity_counts["HIGH"] + severity_counts["MEDIUM"] + severity_counts["LOW"]

    return {
        "metric_id": "M10",
        "metric_name": "Bandit Security Findings",
        "tool": "Bandit",
        "status": "completed",
        "raw_output": result["stdout"],
        "value": total_findings,                         # tool-native total from metrics._totals
        "details": {
            "by_severity": severity_counts,              # tool-native severity counts
            "by_confidence": confidence_counts,          # tool-native confidence counts
            "findings": results_list                     # full list with test IDs, descriptions, line numbers
        }
    }


def run_m11_semgrep_security(filepath):
    """
    M11: Semgrep Security Patterns — scans for security vulnerabilities
    using Semgrep's curated "security-audit" ruleset. This catches issues
    like command injection, path traversal, and unsafe regex patterns.

    Tool:    Semgrep
    Command: semgrep --config=p/security-audit --json --quiet <file>
    Output:  JSON with findings, each tagged with a severity level
             (INFO / WARNING / ERROR) defined by the rule author
    """
    result = _run_command([
        "semgrep",
        "--config=p/security-audit",    # curated security ruleset from Semgrep registry
        "--json",                       # structured JSON output
        "--quiet",                      # suppress progress messages
        filepath
    ])

    if result["returncode"] == -1:
        return {
            "metric_id": "M11",
            "metric_name": "Semgrep Security Patterns",
            "tool": "Semgrep",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    # Parse Semgrep's JSON output
    try:
        parsed = json.loads(result["stdout"]) if result["stdout"] else {}
    except json.JSONDecodeError:
        parsed = {}

    results_list = parsed.get("results", [])

    # Count findings by severity
    severity_counts = {"INFO": 0, "WARNING": 0, "ERROR": 0}
    for finding in results_list:
        severity = finding.get("extra", {}).get("severity", "INFO")
        severity_counts[severity] = severity_counts.get(severity, 0) + 1

    return {
        "metric_id": "M11",
        "metric_name": "Semgrep Security Patterns",
        "tool": "Semgrep",
        "status": "completed",
        "raw_output": result["stdout"],
        "value": len(results_list),                  # total number of findings
        "details": {
            "by_severity": severity_counts,
            "findings": results_list
        }
    }


def run_m12_owasp_top10(filepath):
    """
    M12: OWASP Top 10 Hits — scans for the 10 most critical web application
    security risks as defined by the OWASP foundation. These include
    injection, broken access control, and cryptographic failures.

    Tool:    Semgrep
    Command: semgrep --config=p/owasp-top-ten --json --quiet <file>
    Output:  JSON with findings mapped to OWASP categories (A01-A10)
             Any match means the code has a known OWASP risk pattern
    """
    result = _run_command([
        "semgrep",
        "--config=p/owasp-top-ten",     # OWASP Top 10 specific ruleset
        "--json",
        "--quiet",
        filepath
    ])

    if result["returncode"] == -1:
        return {
            "metric_id": "M12",
            "metric_name": "OWASP Top 10 Hits",
            "tool": "Semgrep",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    try:
        parsed = json.loads(result["stdout"]) if result["stdout"] else {}
    except json.JSONDecodeError:
        parsed = {}

    results_list = parsed.get("results", [])

    return {
        "metric_id": "M12",
        "metric_name": "OWASP Top 10 Hits",
        "tool": "Semgrep",
        "status": "completed",
        "raw_output": result["stdout"],
        "value": len(results_list),                  # number of OWASP violations
        "details": {
            "findings": results_list
        }
    }


def run_m13_hardcoded_secrets(filepath):
    """
    M13: Hardcoded Secrets — detects passwords, API keys, tokens, and
    other credentials that are written directly in the source code.
    This is dangerous because anyone who can see the code can steal
    the credentials.

    Tool:    detect-secrets (by Yelp)
    Command: detect-secrets scan <file>
    Output:  JSON with a list of detected secrets, their types, and locations
             Uses both regex patterns and Shannon entropy (randomness detection)
    """
    result = _run_command(["detect-secrets", "scan", filepath])

    if result["returncode"] == -1:
        return {
            "metric_id": "M13",
            "metric_name": "Hardcoded Secrets",
            "tool": "detect-secrets",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    # Parse detect-secrets JSON output
    try:
        parsed = json.loads(result["stdout"]) if result["stdout"] else {}
    except json.JSONDecodeError:
        parsed = {}

    # detect-secrets output structure: {"results": {"filename": [list of secrets]}}
    secrets_by_file = parsed.get("results", {})
    all_secrets = []
    for filename, secrets in secrets_by_file.items():
        for secret in secrets:
            all_secrets.append({
                "type": secret.get("type", "unknown"),             # e.g. "High Entropy String", "Secret Keyword"
                "line": secret.get("line_number", 0),
                "file": filename,
                "hashed_secret": secret.get("hashed_secret", ""),  # hash of the secret (for tracking, not the actual value)
                "is_verified": secret.get("is_verified", False)    # whether the secret was verified as real
            })

    # Also capture what plugins and filters were used (useful for understanding coverage)
    plugins_used = [p.get("name", "?") for p in parsed.get("plugins_used", [])]
    filters_used = [f.get("path", "?") for f in parsed.get("filters_used", [])]

    return {
        "metric_id": "M13",
        "metric_name": "Hardcoded Secrets",
        "tool": "detect-secrets",
        "status": "completed",
        "raw_output": result["stdout"],
        "value": len(all_secrets),                   # number of secrets found
        "details": {
            "secrets": all_secrets,                  # list with type, location, hash, verification
            "plugins_used": plugins_used,            # which detectors were active
            "filters_used": filters_used             # which filters reduced false alarms
        }
    }


def run_m14_dependency_cves(requirements_path):
    """
    M14: Dependency CVEs — checks if the project's third-party libraries
    have known security vulnerabilities (CVEs). Even if YOUR code is secure,
    a vulnerable library can be exploited by attackers.

    Tool:    pip-audit
    Command: pip-audit -r requirements.txt --format=json
    Output:  JSON with vulnerable packages, their CVE IDs, and CVSS scores
             CVSS: LOW (0.1-3.9) / MEDIUM (4.0-6.9) / HIGH (7.0-8.9) / CRITICAL (9.0-10.0)

    NOTE:    This is a per-PROJECT metric, not per-file.
             It requires a requirements.txt file, not a .py file.
    """
    # Check if the requirements file exists
    if not os.path.exists(requirements_path):
        return {
            "metric_id": "M14",
            "metric_name": "Dependency CVEs",
            "tool": "pip-audit",
            "status": "skipped",
            "raw_output": f"Requirements file not found: {requirements_path}",
            "value": None,
            "details": {"reason": "no requirements.txt file provided"}
        }

    result = _run_command([
        "pip-audit",
        "-r", requirements_path,        # path to requirements.txt
        "--format=json"                  # structured output
    ])

    if result["returncode"] == -1:
        return {
            "metric_id": "M14",
            "metric_name": "Dependency CVEs",
            "tool": "pip-audit",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    # Parse pip-audit JSON output
    try:
        parsed = json.loads(result["stdout"]) if result["stdout"] else {}
    except json.JSONDecodeError:
        parsed = {}

    # pip-audit returns a list of vulnerable dependencies
    vulnerabilities = parsed if isinstance(parsed, list) else parsed.get("dependencies", [])

    # Filter to only entries that have actual vulnerabilities
    vulnerable = [dep for dep in vulnerabilities if dep.get("vulns", [])]

    return {
        "metric_id": "M14",
        "metric_name": "Dependency CVEs",
        "tool": "pip-audit",
        "status": "completed",
        "raw_output": result["stdout"],
        "value": len(vulnerable),                    # number of vulnerable dependencies
        "details": {
            "vulnerabilities": vulnerable            # full list with CVE IDs and details
        }
    }


# ===========================================================================
# RELIABILITY METRICS (M15, M16)
# ===========================================================================
# These check whether the code is likely to behave correctly and consistently.
# Bug-prone patterns can cause subtle failures that are hard to track down.
# ===========================================================================


def run_m15_bugbear_patterns(filepath):
    """
    M15: Bug-Prone Patterns (Bugbear) — detects Python code patterns
    that are technically valid but almost certainly wrong or dangerous.
    Examples: mutable default arguments, bare except clauses,
    assert on tuples (always True), and redundant comparisons.

    Tool:    Ruff (reimplements flake8-bugbear)
    Command: ruff check <file> --select=B --output-format=json (details)
             ruff check <file> --select=B --output-format=json --statistics (native counts)
    Output:  JSON array of findings + per-code native counts from --statistics
             B = flake8-bugbear rules (B001-B950)
    """
    # Run 1: Get detailed findings (JSON array with line numbers, codes, messages)
    result_detail = _run_command([
        "ruff", "check", filepath,
        "--select=B",
        "--output-format=json"
    ])

    if result_detail["returncode"] == -1:
        return {
            "metric_id": "M15",
            "metric_name": "Bug-Prone Patterns (Bugbear)",
            "tool": "Ruff",
            "status": "error",
            "raw_output": result_detail["stderr"],
            "value": None,
            "details": None
        }

    # Parse detailed findings
    try:
        findings = json.loads(result_detail["stdout"]) if result_detail["stdout"] else []
    except json.JSONDecodeError:
        findings = []

    # Run 2: Get Ruff's native per-code counts via --statistics
    # Output: [{"code":"B006","name":"...","count":1}, ...]
    result_stats = _run_command([
        "ruff", "check", filepath,
        "--select=B",
        "--output-format=json",
        "--statistics"
    ])

    # Parse native counts from --statistics
    stats_by_code = {}
    total_from_tool = 0
    try:
        stats = json.loads(result_stats["stdout"]) if result_stats["stdout"] else []
        for entry in stats:
            code = entry.get("code", "?")
            count = entry.get("count", 0)
            stats_by_code[code] = {
                "count": count,
                "name": entry.get("name", ""),              # human-readable rule name
                "fixable": entry.get("fixable", False),     # can Ruff auto-fix this?
                "fixable_count": entry.get("fixable_count", 0)  # how many are auto-fixable
            }
            total_from_tool += count
    except json.JSONDecodeError:
        total_from_tool = len(findings)  # fallback to counting

    return {
        "metric_id": "M15",
        "metric_name": "Bug-Prone Patterns (Bugbear)",
        "tool": "Ruff",
        "status": "completed",
        "raw_output": result_detail["stdout"],
        "value": total_from_tool,                        # tool-native total from --statistics
        "details": {
            "findings": findings,                        # full list with codes and descriptions
            "by_code": stats_by_code                     # tool-native per-code counts + fixable info
        }
    }


def run_m16_compilation_check(filepath):
    """
    M16: Compilation Check — the most basic check: can Python even
    read this file? If the code has syntax errors (missing colons,
    unmatched brackets, invalid keywords), it won't compile at all.

    Tool:    py_compile (Python standard library)
    Command: python3 -m py_compile <file>
    Output:  Exit 0 = valid Python syntax
             Exit non-zero = syntax error (SyntaxError exception)
    """
    result = _run_command(["python3", "-m", "py_compile", filepath])

    if result["returncode"] == -1:
        return {
            "metric_id": "M16",
            "metric_name": "Compilation Check",
            "tool": "py_compile",
            "status": "error",
            "raw_output": result["stderr"],
            "value": None,
            "details": None
        }

    # Exit code 0 means the file compiled successfully
    compiles = result["returncode"] == 0

    return {
        "metric_id": "M16",
        "metric_name": "Compilation Check",
        "tool": "py_compile",
        "status": "completed",
        "raw_output": result["stderr"] if not compiles else "OK",
        "value": compiles,                           # True = compiles, False = syntax error
        "details": {
            "error_message": result["stderr"] if not compiles else None
        }
    }


# ===========================================================================
# CONVENIENCE: Run all metrics at once, or run a specific subset
# ===========================================================================


# This dictionary maps metric IDs to their runner functions.
# It makes it easy to look up and call any metric by its ID string.
METRIC_RUNNERS = {
    "M1":  run_m01_cyclomatic_complexity,
    "M2":  run_m02_cognitive_complexity,
    "M3":  run_m03_maintainability_index,
    "M4":  run_m04_pylint_score,
    "M5":  run_m05_style_violations,
    "M6":  run_m06_dead_code,
    "M7":  run_m07_code_duplication,
    "M8":  run_m08_type_errors,
    "M9":  run_m09_docstring_coverage,
    "M10": run_m10_bandit_security,
    "M11": run_m11_semgrep_security,
    "M12": run_m12_owasp_top10,
    "M13": run_m13_hardcoded_secrets,
    "M14": run_m14_dependency_cves,       # NOTE: takes requirements.txt path, not .py file
    "M15": run_m15_bugbear_patterns,
    "M16": run_m16_compilation_check,
}


def run_selected_metrics(filepath, metric_ids):
    """
    Run only the metrics specified by their IDs.

    Args:
        filepath:    path to the Python file to analyze
        metric_ids:  list of metric IDs, e.g. ["M1", "M5", "M10"]

    Returns:
        list of result dictionaries, one per metric
    """
    results = []
    for metric_id in metric_ids:
        runner = METRIC_RUNNERS.get(metric_id)
        if runner is None:
            results.append({
                "metric_id": metric_id,
                "metric_name": "Unknown",
                "tool": "N/A",
                "status": "error",
                "raw_output": f"No runner found for metric {metric_id}",
                "value": None,
                "details": None
            })
            continue

        # M14 needs a requirements.txt, not a .py file
        if metric_id == "M14":
            # Look for requirements.txt in the same directory as the Python file
            req_path = os.path.join(os.path.dirname(filepath), "requirements.txt")
            results.append(runner(req_path))
        else:
            results.append(runner(filepath))

    return results


def run_all_metrics(filepath):
    """
    Run all 16 metrics on the given Python file.

    Args:
        filepath: path to the Python file to analyze

    Returns:
        list of 16 result dictionaries, one per metric
    """
    all_ids = [f"M{i}" for i in range(1, 17)]
    return run_selected_metrics(filepath, all_ids)


# ===========================================================================
# SELF-TEST — run "python metrics_runner.py" to test all 16 metrics
# ===========================================================================
if __name__ == "__main__":
    import sys

    # Use the file passed as argument, or default to test_bad_code.py
    test_file = sys.argv[1] if len(sys.argv) > 1 else "test_bad_code.py"

    print(f"Testing metrics_runner on: {test_file}")
    print("=" * 70)

    all_ids = [f"M{i}" for i in range(1, 17)]
    results = run_selected_metrics(test_file, all_ids)

    for r in results:
        mid = r.get("metric_id", "?")
        name = r.get("metric_name", "?")
        value = r.get("value", "?")
        error = r.get("error")
        # Findings are inside "details" but under different keys per metric
        details = r.get("details", {})
        count = 0
        if isinstance(details, dict):
            # Try common keys: findings, unused_items, functions, etc.
            for key in ["findings", "unused_items", "functions", "errors", "secrets", "vulnerabilities"]:
                items = details.get(key, [])
                if isinstance(items, list) and len(items) > 0:
                    count = len(items)
                    break

        if error:
            print(f"  {mid:4s} ❌ ERROR: {error}")
        else:
            print(f"  {mid:4s} ✅ value={value}, details={count}  — {name}")

    print("=" * 70)
    print(f"Done. {len(results)} metrics ran.")
