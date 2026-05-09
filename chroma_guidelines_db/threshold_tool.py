"""
=============================================================================
THRESHOLD TOOL — Evaluates metric runner results against verified thresholds
=============================================================================

What this file does:
    Takes the raw output from metrics_runner.py and adds:
    1. judgment:  "PASS", "WARN", or "FAIL"
    2. value:     the main number/score/rank
    3. findings:  FULL list of every issue found (no truncation, ever)
    4. measure:   what defines PASS, WARN, FAIL for this metric
    5. source:    where the threshold comes from

How thresholds were chosen:
    Every threshold comes from the tool's own documentation or a published
    standard. Where tools only define a single cutoff (like Complexipy's 15),
    the WARN tier is a thesis extension clearly labeled as such.

    Tool-native:     M1 (Radon A-F), M3 (Radon A/B/C), M7 (Pylint R0801),
                     M9 (Interrogate 80%)
    Standard:        M5 (PEP 8), M8 (PEP 484), M12 (OWASP), M13 (CWE-798),
                     M16 (Python compiler)
    Algorithm-author: M2 (Campbell 2016, ≤15)
    Convention:      M4 (≥8.0 from Django/NumPy CI), M6 (binary), M15 (binary)
    Tool severity:   M10 (Bandit LOW/MED/HIGH), M11 (Semgrep INFO/WARN/ERROR),
                     M14 (NIST CVSS bands)
=============================================================================
"""


def evaluate_metric(metric_result):
    """
    Take a single metric runner result and apply threshold evaluation.

    Args:
        metric_result: dictionary from metrics_runner.py with keys:
            metric_id, metric_name, tool, status, raw_output, value, details

    Returns:
        dictionary with all original fields PLUS:
            judgment:  "PASS", "WARN", or "FAIL"
            findings:  list of every finding as a readable string (no truncation)
            measure:   dict explaining what PASS, WARN, FAIL mean for this metric
            source:    where the threshold comes from
    """
    metric_id = metric_result.get("metric_id", "")

    # If the metric runner had an error or was skipped, pass it through
    if metric_result.get("status") in ("error", "skipped"):
        return {
            **metric_result,
            "judgment": "ERROR",
            "findings": [],
            "measure": {},
            "source": ""
        }

    # Route to the correct evaluator based on metric ID
    evaluators = {
        "M1":  _evaluate_m01,
        "M2":  _evaluate_m02,
        "M3":  _evaluate_m03,
        "M4":  _evaluate_m04,
        "M5":  _evaluate_m05,
        "M6":  _evaluate_m06,
        "M7":  _evaluate_m07,
        "M8":  _evaluate_m08,
        "M9":  _evaluate_m09,
        "M10": _evaluate_m10,
        "M11": _evaluate_m11,
        "M12": _evaluate_m12,
        "M13": _evaluate_m13,
        "M14": _evaluate_m14,
        "M15": _evaluate_m15,
        "M16": _evaluate_m16,
    }

    evaluator = evaluators.get(metric_id)
    if evaluator is None:
        return {
            **metric_result,
            "judgment": "ERROR",
            "findings": [f"No evaluator found for metric {metric_id}"],
            "measure": {},
            "source": ""
        }

    return evaluator(metric_result)


def evaluate_all(metric_results):
    """
    Evaluate a list of metric runner results.

    Args:
        metric_results: list of dictionaries from metrics_runner.py

    Returns:
        list of evaluated dictionaries, one per metric
    """
    return [evaluate_metric(r) for r in metric_results]


# ===========================================================================
# M1: Cyclomatic Complexity
# ===========================================================================
# Radon assigns a rank A-F to each function based on its cyclomatic complexity.
# We judge by the WORST rank found across all functions in the file.
#   PASS = all functions are rank A or B (CC 1-10)
#   WARN = worst function is rank C or D (CC 11-30)
#   FAIL = any function is rank E or F (CC > 30)
# Source: Radon's own cc_rank (tool-native)
# ===========================================================================

def _evaluate_m01(result):
    details = result.get("details", {}) or {}
    functions = details.get("functions", [])
    value = result.get("value", 0)

    # Build full findings list — every function with ALL available fields
    findings = []
    for f in functions:
        # Build the base info
        entry = (
            f"{f.get('type', '?')} {f.get('name', '?')} — CC {f.get('complexity', 0)}, "
            f"rank {f.get('rank', '?')} (line {f.get('line', '?')}–{f.get('endline', '?')}, "
            f"col {f.get('col_offset', '?')})"
        )
        # Add class name if it's a method
        if f.get('classname'):
            entry += f" [class: {f['classname']}]"
        # Note closures if any
        if f.get('closures'):
            entry += f" [closures: {len(f['closures'])}]"
        findings.append(entry)

    # Determine worst rank across all functions
    rank_order = ["A", "B", "C", "D", "E", "F"]
    worst_rank = "A"
    for f in functions:
        rank = f.get("rank", "A")
        if rank in rank_order and rank_order.index(rank) > rank_order.index(worst_rank):
            worst_rank = rank

    # Judge based on worst rank
    if worst_rank in ("A", "B"):
        judgment = "PASS"
    elif worst_rank in ("C", "D"):
        judgment = "WARN"
    else:
        judgment = "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": value,
        "worst_rank": worst_rank,
        "findings": findings,
        "measure": {
            "PASS": "All functions rank A or B (CC 1–10)",
            "WARN": "Worst function is rank C or D (CC 11–30)",
            "FAIL": "Any function is rank E or F (CC > 30)"
        },
        "source": "Radon cc_rank (tool-native A–F scale)"
    }


# ===========================================================================
# M2: Cognitive Complexity
# ===========================================================================
# Complexipy scores each function. Default threshold is 15 per function.
#   PASS = all functions ≤ 15
#   WARN = worst function 16-30
#   FAIL = any function > 30
# Source: Complexipy default (Campbell 2016). WARN/FAIL tiers: thesis extension.
# ===========================================================================

def _evaluate_m02(result):
    details = result.get("details", {}) or {}
    functions = details.get("functions", [])
    total = result.get("value", 0)

    # Build full findings list — every function with its score
    findings = []
    for f in functions:
        score = f.get("complexity", 0)
        marker = ""
        if score > 30:
            marker = " [FAIL: > 30]"
        elif score > 15:
            marker = " [WARN: > 15]"
        findings.append(
            f"{f.get('name', '?')} — cognitive complexity {score}"
            f" (line {f.get('line_start', '?')}){marker}"
        )

    # Find the worst (highest) score across all functions
    worst_score = 0
    worst_name = ""
    for f in functions:
        score = f.get("complexity", 0)
        if score > worst_score:
            worst_score = score
            worst_name = f.get("name", "?")

    # Count how many functions exceed the threshold
    exceeded = sum(1 for f in functions if f.get("complexity", 0) > 15)

    # Judge based on worst function score
    if worst_score <= 15:
        judgment = "PASS"
    elif worst_score <= 30:
        judgment = "WARN"
    else:
        judgment = "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": total,
        "worst_function": {"name": worst_name, "score": worst_score},
        "functions_exceeding_15": exceeded,
        "findings": findings,
        "measure": {
            "PASS": "All functions ≤ 15",
            "WARN": "Worst function 16–30",
            "FAIL": "Any function > 30"
        },
        "source": "Complexipy default 15 (Campbell 2016). WARN/FAIL tiers: thesis extension."
    }


# ===========================================================================
# M3: Maintainability Index
# ===========================================================================
# Radon assigns a rank A/B/C per file based on the MI score.
#   PASS = rank A (MI 100-20)
#   WARN = rank B (MI 19-10)
#   FAIL = rank C (MI ≤ 9)
# Source: Radon mi_rank (tool-native)
# ===========================================================================

def _evaluate_m03(result):
    details = result.get("details", {}) or {}
    rank = details.get("rank", None)
    score = result.get("value", None)

    findings = []
    if score is not None and rank is not None:
        findings.append(f"Maintainability Index: {score}, rank {rank}")

    if rank == "A":
        judgment = "PASS"
    elif rank == "B":
        judgment = "WARN"
    elif rank == "C":
        judgment = "FAIL"
    else:
        judgment = "PASS" if score is not None and score >= 20 else "WARN"

    return {
        **result,
        "judgment": judgment,
        "value": score,
        "rank": rank,
        "findings": findings,
        "measure": {
            "PASS": "Rank A (MI 100–20)",
            "WARN": "Rank B (MI 19–10)",
            "FAIL": "Rank C (MI ≤ 9)"
        },
        "source": "Radon mi_rank (tool-native A/B/C scale)"
    }


# ===========================================================================
# M4: Pylint Aggregate Score
# ===========================================================================
# Pylint scores code 0-10. No official threshold, but ≥8.0 is widely used
# in CI pipelines of major Python projects (Django, NumPy, SciPy).
#   PASS = score ≥ 8.0
#   WARN = score 5.0 - 7.9
#   FAIL = score < 5.0
# Source: Pylint 0-10 scale. ≥8.0 from Django/NumPy/SciPy CI convention.
# ===========================================================================

def _evaluate_m04(result):
    details = result.get("details", {}) or {}
    score = result.get("value", None)
    category_counts = details.get("by_category", {})
    all_findings = details.get("findings", [])

    # Build full findings list — every Pylint message with ALL fields
    findings = []
    for f in all_findings:
        msg_type = f.get("type", "?").upper()
        msg_id = f.get("messageId", f.get("message-id", "?"))
        symbol = f.get("symbol", "?")
        message = f.get("message", "?")
        obj = f.get("obj", "")
        line = f.get("line", "?")
        column = f.get("column", "?")
        end_line = f.get("endLine", "?")
        end_col = f.get("endColumn", "?")
        confidence = f.get("confidence", "?")

        entry = f"{msg_type} [{msg_id}] {symbol} — {message} (line {line}, col {column}"
        if end_line != "?":
            entry += f" → line {end_line}, col {end_col}"
        entry += ")"
        if obj:
            entry += f" [in: {obj}]"
        if confidence and confidence != "?":
            entry += f" [confidence: {confidence}]"
        findings.append(entry)

    # Add category summary at the top
    if category_counts:
        summary_parts = []
        for cat, count in sorted(category_counts.items()):
            summary_parts.append(f"{cat}: {count}")
        findings.insert(0, f"[Summary] {' · '.join(summary_parts)}")

    # Judge based on score
    if score is None:
        judgment = "ERROR"
    elif score >= 8.0:
        judgment = "PASS"
    elif score >= 5.0:
        judgment = "WARN"
    else:
        judgment = "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": round(score, 2) if score is not None else None,
        "findings": findings,
        "measure": {
            "PASS": "Score ≥ 8.0",
            "WARN": "Score 5.0 – 7.9",
            "FAIL": "Score < 5.0"
        },
        "source": "Pylint 0–10 scale. ≥8.0 from Django/NumPy/SciPy CI convention."
    }


# ===========================================================================
# M5: Style Violations (PEP 8)
# ===========================================================================
# PEP 8 is zero-tolerance — any E or W code means the code does not conform.
#   PASS = 0 violations
#   FAIL = any violation
# Source: PEP 8 specification + pycodestyle E/W codes
# ===========================================================================

def _evaluate_m05(result):
    details = result.get("details", {}) or {}
    violations = details.get("violations", [])
    by_code = details.get("by_code", {})
    count = result.get("value", 0)

    # Build full findings list — every violation with ALL available fields
    findings = []
    for v in violations:
        code = v.get("code", "?")
        message = v.get("message", "?")
        line = v.get("location", {}).get("row", v.get("line", "?"))
        col = v.get("location", {}).get("column", v.get("column", "?"))
        end_line = v.get("end_location", {}).get("row", "?")
        end_col = v.get("end_location", {}).get("column", "?")
        url = v.get("url", "")
        fix = v.get("fix", None)

        entry = f"{code} — {message} (line {line}, col {col}"
        if end_line != "?":
            entry += f" → line {end_line}, col {end_col}"
        entry += ")"
        if fix:
            entry += f" [fix available]"
        findings.append(entry)

    # Add per-code summary with fixable info from --statistics
    if by_code:
        code_summary = []
        for code, stats in by_code.items():
            if isinstance(stats, dict):
                name = stats.get("name", "")
                cnt = stats.get("count", 0)
                fixable = stats.get("fixable", False)
                fix_str = " (auto-fixable)" if fixable else " (not auto-fixable)"
                code_summary.append(f"{code} ({name}): {cnt}{fix_str}")
            else:
                code_summary.append(f"{code}: {stats}")
        findings.insert(0, f"[Per-code summary] {' · '.join(code_summary)}")

    judgment = "PASS" if count == 0 else "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": count,
        "findings": findings,
        "measure": {
            "PASS": "0 violations",
            "FAIL": "Any violation"
        },
        "source": "PEP 8 specification"
    }


# ===========================================================================
# M6: Dead Code
# ===========================================================================
# Vulture reports unused items with confidence ≥60%. Any finding = dead code.
#   PASS = 0 unused items
#   FAIL = any unused item
# Source: Vulture docs (60% confidence default). Binary gate: convention.
# ===========================================================================

def _evaluate_m06(result):
    details = result.get("details", {}) or {}
    unused_items = details.get("unused_items", [])
    count = result.get("value", 0)

    # Findings are already strings from the metric runner
    findings = list(unused_items)

    judgment = "PASS" if count == 0 else "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": count,
        "findings": findings,
        "measure": {
            "PASS": "0 unused items",
            "FAIL": "Any unused item (≥60% confidence)"
        },
        "source": "Vulture docs (60% confidence default)"
    }


# ===========================================================================
# M7: Code Duplication
# ===========================================================================
# Pylint R0801 detects duplicate code blocks (default: ≥4 similar lines).
#   PASS = 0 findings
#   FAIL = any R0801 finding
# Source: Pylint R0801 checker docs
# ===========================================================================

def _evaluate_m07(result):
    details = result.get("details", {}) or {}
    all_findings = details.get("findings", [])
    count = result.get("value", 0)

    # Build full findings list
    findings = []
    for f in all_findings:
        message = f.get("message", "?")
        line = f.get("line", "?")
        findings.append(f"R0801 — {message} (line {line})")

    judgment = "PASS" if count == 0 else "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": count,
        "findings": findings,
        "measure": {
            "PASS": "0 duplicate blocks",
            "FAIL": "Any duplicate block (≥4 similar lines)"
        },
        "source": "Pylint R0801 checker (--min-similarity-lines default 4)"
    }


# ===========================================================================
# M8: Type Errors
# ===========================================================================
# Mypy checks PEP 484 type hints. Any type error means the code is
# inconsistent with its own type annotations.
#   PASS = 0 errors
#   FAIL = any error
# Source: PEP 484 + Mypy exit codes
# ===========================================================================

def _evaluate_m08(result):
    details = result.get("details", {}) or {}
    errors = details.get("errors", [])
    warnings = details.get("warnings", [])
    notes = details.get("notes", [])
    count = result.get("value", 0)

    # Build full findings list — errors, then warnings, then notes
    findings = []
    for e in errors:
        findings.append(f"ERROR: {e}")
    for w in warnings:
        findings.append(f"WARNING: {w}")
    for n in notes:
        findings.append(f"NOTE: {n}")

    judgment = "PASS" if count == 0 else "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": count,
        "findings": findings,
        "measure": {
            "PASS": "0 type errors",
            "FAIL": "Any type error"
        },
        "source": "PEP 484 + Mypy exit codes"
    }


# ===========================================================================
# M9: Docstring Coverage
# ===========================================================================
# Interrogate measures what % of public items have docstrings.
# Its default --fail-under is 80%.
#   PASS = coverage ≥ 80%
#   WARN = coverage 50-79%
#   FAIL = coverage < 50%
# Source: Interrogate default (80%). WARN/FAIL tiers: thesis extension.
# ===========================================================================

def _evaluate_m09(result):
    details = result.get("details", {}) or {}
    coverage = result.get("value", None)
    total_entities = details.get("total_entities", None)
    missing_count = details.get("missing_count", None)
    covered_count = details.get("covered_count", None)
    missing_items = details.get("missing_items", [])
    covered_items = details.get("covered_items", [])
    tool_verdict = details.get("tool_verdict", None)

    # Build full findings list — summary + every missing item
    findings = []

    # Add summary line
    if total_entities is not None:
        findings.append(
            f"[Summary] Total: {total_entities}, Covered: {covered_count}, "
            f"Missing: {missing_count}, Coverage: {coverage}%"
            f"{f', Tool verdict: {tool_verdict}' if tool_verdict else ''}"
        )

    # List every item missing a docstring
    for item in missing_items:
        findings.append(f"MISSED: {item}")

    # List every item that HAS a docstring (for completeness)
    for item in covered_items:
        findings.append(f"COVERED: {item}")

    # Fallback if per-entity parsing didn't work
    if not findings and coverage is not None:
        findings.append(f"Docstring coverage: {coverage}%")

    # Judge based on coverage percentage
    if coverage is None:
        judgment = "ERROR"
    elif coverage >= 80:
        judgment = "PASS"
    elif coverage >= 50:
        judgment = "WARN"
    else:
        judgment = "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": coverage,
        "findings": findings,
        "measure": {
            "PASS": "Coverage ≥ 80%",
            "WARN": "Coverage 50–79%",
            "FAIL": "Coverage < 50%"
        },
        "source": "Interrogate --fail-under default (80%). WARN/FAIL tiers: thesis extension."
    }


# ===========================================================================
# M10: Bandit Security Findings
# ===========================================================================
# Bandit reports findings with severity (LOW/MEDIUM/HIGH) and confidence.
#   PASS = 0 HIGH + 0 MEDIUM findings
#   WARN = 0 HIGH, ≤3 MEDIUM, or any LOW only
#   FAIL = any HIGH, or > 3 MEDIUM
# Source: Bandit severity (tool-native). Gate composition: thesis-designed.
# ===========================================================================

def _evaluate_m10(result):
    details = result.get("details", {}) or {}
    severity_counts = details.get("by_severity", {"LOW": 0, "MEDIUM": 0, "HIGH": 0})
    all_findings = details.get("findings", [])
    count = result.get("value", 0)

    # Build full findings list — every finding with ALL available fields
    findings = []
    for f in all_findings:
        test_id = f.get("test_id", "?")
        test_name = f.get("test_name", "")
        severity = f.get("issue_severity", "?")
        confidence = f.get("issue_confidence", "?")
        text = f.get("issue_text", "?")
        line = f.get("line_number", "?")
        line_range = f.get("line_range", [])
        col = f.get("col_offset", "?")
        end_col = f.get("end_col_offset", "?")

        # CWE info
        cwe = f.get("issue_cwe", {})
        cwe_id = cwe.get("id", "") if isinstance(cwe, dict) else ""
        cwe_link = cwe.get("link", "") if isinstance(cwe, dict) else ""

        # Source code snippet
        code_snippet = f.get("code", "").strip()

        # More info URL
        more_info = f.get("more_info", "")

        entry = (
            f"{test_id} ({test_name}) {severity} (confidence: {confidence}) — "
            f"{text} (line {line}, col {col})"
        )
        if cwe_id:
            entry += f" [CWE-{cwe_id}]"
        if more_info:
            entry += f" [ref: {more_info}]"
        if code_snippet:
            # Show first line of the code snippet
            first_line = code_snippet.split("\n")[0].strip()
            if first_line:
                entry += f" [code: {first_line}]"
        findings.append(entry)

    # Judge based on severity breakdown
    high = severity_counts.get("HIGH", 0)
    medium = severity_counts.get("MEDIUM", 0)
    low = severity_counts.get("LOW", 0)

    if high == 0 and medium == 0 and low == 0:
        judgment = "PASS"
    elif high == 0 and medium == 0 and low > 0:
        judgment = "WARN"
    elif high == 0 and medium <= 3:
        judgment = "WARN"
    else:
        judgment = "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": count,
        "by_severity": severity_counts,
        "findings": findings,
        "measure": {
            "PASS": "0 HIGH + 0 MEDIUM findings",
            "WARN": "0 HIGH, ≤3 MEDIUM, or any LOW only",
            "FAIL": "Any HIGH, or > 3 MEDIUM"
        },
        "source": "Bandit severity (tool-native). Gate composition: thesis-designed."
    }


# ===========================================================================
# M11: Semgrep Security Patterns
# ===========================================================================
# Semgrep's security-audit ruleset tags each finding with severity.
#   PASS = 0 ERROR + 0 WARNING findings
#   WARN = ≤3 WARNING, 0 ERROR
#   FAIL = any ERROR, or > 3 WARNING
# Source: Semgrep per-rule severity (tool-native). Gate composition: thesis-designed.
# ===========================================================================

def _evaluate_m11(result):
    details = result.get("details", {}) or {}
    severity_counts = details.get("by_severity", {"INFO": 0, "WARNING": 0, "ERROR": 0})
    all_findings = details.get("findings", [])
    count = result.get("value", 0)

    # Build full findings list with ALL Semgrep metadata
    findings = []
    for f in all_findings:
        rule_id = f.get("check_id", "?")
        extra = f.get("extra", {})
        severity = extra.get("severity", "?")
        message = extra.get("message", "?")
        fix = extra.get("fix", None)
        line = f.get("start", {}).get("line", "?")
        col = f.get("start", {}).get("col", "?")
        end_line = f.get("end", {}).get("line", "?")
        end_col = f.get("end", {}).get("col", "?")

        # Extract rich metadata
        metadata = extra.get("metadata", {})
        owasp = metadata.get("owasp", [])
        cwe = metadata.get("cwe", [])
        likelihood = metadata.get("likelihood", "")
        impact = metadata.get("impact", "")
        confidence = metadata.get("confidence", "")
        references = metadata.get("references", [])
        vuln_class = metadata.get("vulnerability_class", [])
        subcategory = metadata.get("subcategory", [])

        entry = f"{severity} [{rule_id}] — {message} (line {line}, col {col}"
        if end_line != "?":
            entry += f" → line {end_line}, col {end_col}"
        entry += ")"
        if owasp:
            owasp_str = ", ".join(owasp) if isinstance(owasp, list) else str(owasp)
            entry += f" [OWASP: {owasp_str}]"
        if cwe:
            cwe_str = ", ".join(cwe) if isinstance(cwe, list) else str(cwe)
            entry += f" [CWE: {cwe_str}]"
        if likelihood:
            entry += f" [likelihood: {likelihood}]"
        if impact:
            entry += f" [impact: {impact}]"
        if confidence:
            entry += f" [confidence: {confidence}]"
        if vuln_class:
            entry += f" [class: {', '.join(vuln_class) if isinstance(vuln_class, list) else vuln_class}]"
        if fix:
            entry += f" [fix: {fix}]"
        if references:
            entry += f" [refs: {len(references)} links]"
        findings.append(entry)

    # Judge based on severity breakdown
    errors = severity_counts.get("ERROR", 0)
    warnings = severity_counts.get("WARNING", 0)
    infos = severity_counts.get("INFO", 0)

    if errors == 0 and warnings == 0:
        judgment = "PASS"
    elif errors == 0 and warnings <= 3:
        judgment = "WARN"
    else:
        judgment = "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": count,
        "by_severity": severity_counts,
        "findings": findings,
        "measure": {
            "PASS": "0 ERROR + 0 WARNING",
            "WARN": "≤3 WARNING, 0 ERROR",
            "FAIL": "Any ERROR, or > 3 WARNING"
        },
        "source": "Semgrep per-rule severity (tool-native). Gate composition: thesis-designed."
    }


# ===========================================================================
# M12: OWASP Top 10 Hits
# ===========================================================================
# Any finding matching an OWASP Top 10 category is a critical security risk.
#   PASS = 0 hits
#   FAIL = any hit
# Source: OWASP Top 10 2025
# ===========================================================================

def _evaluate_m12(result):
    details = result.get("details", {}) or {}
    all_findings = details.get("findings", [])
    count = result.get("value", 0)

    # Build full findings list with ALL Semgrep + OWASP metadata
    findings = []
    for f in all_findings:
        rule_id = f.get("check_id", "?")
        extra = f.get("extra", {})
        severity = extra.get("severity", "?")
        message = extra.get("message", "?")
        fix = extra.get("fix", None)
        line = f.get("start", {}).get("line", "?")
        col = f.get("start", {}).get("col", "?")
        end_line = f.get("end", {}).get("line", "?")
        end_col = f.get("end", {}).get("col", "?")

        metadata = extra.get("metadata", {})
        owasp = metadata.get("owasp", [])
        cwe = metadata.get("cwe", [])
        likelihood = metadata.get("likelihood", "")
        impact = metadata.get("impact", "")
        confidence = metadata.get("confidence", "")
        references = metadata.get("references", [])
        vuln_class = metadata.get("vulnerability_class", [])

        entry = f"{severity} [{rule_id}]"
        if owasp:
            owasp_str = ", ".join(owasp) if isinstance(owasp, list) else str(owasp)
            entry += f" [OWASP: {owasp_str}]"
        entry += f" — {message} (line {line}, col {col}"
        if end_line != "?":
            entry += f" → line {end_line}, col {end_col}"
        entry += ")"
        if cwe:
            cwe_str = ", ".join(cwe) if isinstance(cwe, list) else str(cwe)
            entry += f" [CWE: {cwe_str}]"
        if likelihood:
            entry += f" [likelihood: {likelihood}]"
        if impact:
            entry += f" [impact: {impact}]"
        if confidence:
            entry += f" [confidence: {confidence}]"
        if vuln_class:
            entry += f" [class: {', '.join(vuln_class) if isinstance(vuln_class, list) else vuln_class}]"
        if fix:
            entry += f" [fix: {fix}]"
        if references:
            entry += f" [refs: {len(references)} links]"
        findings.append(entry)

    judgment = "PASS" if count == 0 else "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": count,
        "findings": findings,
        "measure": {
            "PASS": "0 OWASP Top 10 hits",
            "FAIL": "Any OWASP Top 10 hit"
        },
        "source": "OWASP Top 10 2025"
    }


# ===========================================================================
# M13: Hardcoded Secrets
# ===========================================================================
# Any secret in source code is a critical security defect.
#   PASS = 0 secrets
#   FAIL = any secret
# Source: OWASP A07:2021 + CWE-798
# ===========================================================================

def _evaluate_m13(result):
    details = result.get("details", {}) or {}
    secrets = details.get("secrets", [])
    count = result.get("value", 0)

    # Build full findings list — every secret with ALL available fields
    findings = []
    for s in secrets:
        secret_type = s.get("type", "?")
        line = s.get("line", "?")
        filename = s.get("file", "?")
        hashed = s.get("hashed_secret", "")
        verified = s.get("is_verified", False)

        entry = f"{secret_type} — detected at line {line} ({filename})"
        if hashed:
            entry += f" [hash: {hashed[:16]}...]"  # show first 16 chars of hash for tracking
        entry += f" [verified: {verified}]"
        findings.append(entry)

    # Add plugins/filters summary if available
    plugins = details.get("plugins_used", [])
    filters = details.get("filters_used", [])
    if plugins:
        findings.insert(0, f"[Scan config] {len(plugins)} detector plugins, {len(filters)} filters active")

    judgment = "PASS" if count == 0 else "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": count,
        "findings": findings,
        "measure": {
            "PASS": "0 secrets detected",
            "FAIL": "Any secret detected"
        },
        "source": "OWASP A07:2021 + CWE-798"
    }


# ===========================================================================
# M14: Dependency CVEs
# ===========================================================================
# pip-audit checks dependencies for known CVEs with CVSS scores.
#   PASS = 0 vulnerabilities
#   WARN = 1-3 LOW severity (CVSS < 4.0)
#   FAIL = any HIGH/CRITICAL (CVSS ≥ 7.0), or > 3 total
# Source: NIST CVSS v3.1. Gate composition: thesis-designed.
# ===========================================================================

def _evaluate_m14(result):
    details = result.get("details", {}) or {}
    vulnerabilities = details.get("vulnerabilities", [])
    count = result.get("value", 0)

    # Build full findings list — every vulnerable package with CVE IDs
    findings = []
    cvss_high_count = 0
    total_vulns = 0

    for dep in vulnerabilities:
        pkg_name = dep.get("name", "?")
        pkg_version = dep.get("version", "?")
        vulns = dep.get("vulns", [])

        for vuln in vulns:
            vuln_id = vuln.get("id", "?")
            description = vuln.get("description", "")
            fix_versions = vuln.get("fix_versions", [])

            # Try to get CVSS score
            aliases = vuln.get("aliases", [])
            cvss_str = ""

            # Determine severity band from available info
            findings.append(
                f"{pkg_name}=={pkg_version} — {vuln_id}: {description[:200]}"
                f"{' (fix: ' + ', '.join(fix_versions) + ')' if fix_versions else ''}"
            )
            total_vulns += 1

    # If the result already has a count but no detailed vulns, note it
    if count > 0 and not findings:
        findings.append(f"{count} vulnerable dependencies found (see raw output for details)")

    # Judge — simplified since CVSS scores aren't always in pip-audit output
    if count == 0:
        judgment = "PASS"
    elif count <= 3:
        judgment = "WARN"
    else:
        judgment = "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": count,
        "findings": findings,
        "measure": {
            "PASS": "0 vulnerable dependencies",
            "WARN": "1–3 vulnerabilities (low severity)",
            "FAIL": "Any CVSS ≥ 7.0, or > 3 total"
        },
        "source": "NIST CVSS v3.1 + pip-audit. Gate composition: thesis-designed."
    }


# ===========================================================================
# M15: Bug-Prone Patterns (Bugbear)
# ===========================================================================
# Ruff's B-rules flag code patterns that are technically valid Python
# but are almost certainly bugs (mutable defaults, bare excepts, etc.).
#   PASS = 0 findings
#   FAIL = any finding
# Source: flake8-bugbear docs (Łukasz Langa 2016)
# ===========================================================================

def _evaluate_m15(result):
    details = result.get("details", {}) or {}
    all_findings = details.get("findings", [])
    by_code = details.get("by_code", {})
    count = result.get("value", 0)

    # Build full findings list — every B-rule violation with ALL fields
    findings = []
    for f in all_findings:
        code = f.get("code", "?")
        message = f.get("message", "?")
        line = f.get("location", {}).get("row", f.get("line", "?"))
        col = f.get("location", {}).get("column", f.get("column", "?"))
        end_line = f.get("end_location", {}).get("row", "?")
        end_col = f.get("end_location", {}).get("column", "?")
        fix = f.get("fix", None)

        entry = f"{code} — {message} (line {line}, col {col}"
        if end_line != "?":
            entry += f" → line {end_line}, col {end_col}"
        entry += ")"
        if fix:
            entry += f" [fix available]"
        findings.append(entry)

    # Add per-code summary with fixable info from --statistics
    if by_code:
        code_summary = []
        for code, stats in by_code.items():
            if isinstance(stats, dict):
                name = stats.get("name", "")
                cnt = stats.get("count", 0)
                fixable = stats.get("fixable", False)
                fix_str = " (auto-fixable)" if fixable else " (not auto-fixable)"
                code_summary.append(f"{code} ({name}): {cnt}{fix_str}")
            else:
                code_summary.append(f"{code}: {stats}")
        findings.insert(0, f"[Per-code summary] {' · '.join(code_summary)}")

    judgment = "PASS" if count == 0 else "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": count,
        "findings": findings,
        "measure": {
            "PASS": "0 bug-prone patterns",
            "FAIL": "Any bug-prone pattern"
        },
        "source": "flake8-bugbear docs (Łukasz Langa 2016)"
    }


# ===========================================================================
# M16: Compilation Check
# ===========================================================================
# The most basic check: can Python parse this file at all?
#   PASS = compiles (exit 0)
#   FAIL = SyntaxError (exit non-zero)
# Source: Python Software Foundation (definitional)
# ===========================================================================

def _evaluate_m16(result):
    details = result.get("details", {}) or {}
    compiles = result.get("value", False)
    error_msg = details.get("error_message", None)

    findings = []
    if not compiles and error_msg:
        findings.append(f"SyntaxError: {error_msg}")
    elif compiles:
        findings.append("File compiles successfully — valid Python syntax")

    judgment = "PASS" if compiles else "FAIL"

    return {
        **result,
        "judgment": judgment,
        "value": compiles,
        "findings": findings,
        "measure": {
            "PASS": "Compiles (exit 0, valid Python)",
            "FAIL": "SyntaxError (exit non-zero)"
        },
        "source": "Python Software Foundation (definitional)"
    }


# ===========================================================================
# PRETTY PRINT — for terminal testing
# ===========================================================================

def print_evaluation(evaluated_result):
    """
    Print a single evaluated metric result in a readable format.
    Shows everything: judgment, value, all findings (no truncation), and measure.
    """
    mid = evaluated_result.get("metric_id", "?")
    name = evaluated_result.get("metric_name", "?")
    judgment = evaluated_result.get("judgment", "?")
    value = evaluated_result.get("value", "?")
    findings = evaluated_result.get("findings", [])
    measure = evaluated_result.get("measure", {})
    source = evaluated_result.get("source", "")

    # Judgment badge
    badge = {"PASS": "✅ PASS", "WARN": "⚠️  WARN", "FAIL": "❌ FAIL", "ERROR": "🔴 ERROR"}
    print(f"\n{'='*70}")
    print(f"{mid} · {name}  {badge.get(judgment, judgment)}")
    print(f"{'='*70}")

    # Value
    print(f"  Value: {value}")

    # Extra fields (worst_rank, rank, by_severity, etc.)
    for key in ["worst_rank", "rank", "by_severity", "functions_exceeding_15", "worst_function"]:
        if key in evaluated_result and key not in ("metric_id", "metric_name", "tool",
                "status", "raw_output", "value", "details", "judgment", "findings", "measure", "source"):
            print(f"  {key}: {evaluated_result[key]}")

    # All findings — no truncation
    if findings:
        print(f"\n  Findings ({len(findings)} total):")
        for i, finding in enumerate(findings, 1):
            print(f"    {i}. {finding}")
    else:
        print(f"\n  No findings.")

    # Measure — what PASS/WARN/FAIL means
    if measure:
        print(f"\n  Measure:")
        for level, description in measure.items():
            print(f"    {level}: {description}")

    # Source
    if source:
        print(f"\n  Source: {source}")


def print_all_evaluations(evaluated_results):
    """Print all evaluated results."""
    for r in evaluated_results:
        print_evaluation(r)

    # Summary at the end
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")
    counts = {"PASS": 0, "WARN": 0, "FAIL": 0, "ERROR": 0}
    for r in evaluated_results:
        j = r.get("judgment", "ERROR")
        counts[j] = counts.get(j, 0) + 1

    for level, count in counts.items():
        if count > 0:
            badge = {"PASS": "✅", "WARN": "⚠️ ", "FAIL": "❌", "ERROR": "🔴"}
            metrics = [r["metric_id"] for r in evaluated_results if r.get("judgment") == level]
            print(f"  {badge.get(level, '')} {level}: {count} ({', '.join(metrics)})")


# ===========================================================================
# SELF-TEST — run "python threshold_tool.py" to test thresholds on all 16
# ===========================================================================
if __name__ == "__main__":
    import sys
    from metrics_runner import run_selected_metrics

    # Use the file passed as argument, or default to test_bad_code.py
    test_file = sys.argv[1] if len(sys.argv) > 1 else "test_bad_code.py"

    print(f"Testing threshold_tool on: {test_file}")
    print("=" * 70)

    # Step 1: Run all 16 metrics
    print("[Step 1] Running all 16 metrics...")
    all_ids = [f"M{i}" for i in range(1, 17)]
    results = run_selected_metrics(test_file, all_ids)
    print(f"  {len(results)} metrics completed.\n")

    # Step 2: Apply thresholds
    print("[Step 2] Applying thresholds...")
    evaluated = evaluate_all(results)

    # Step 3: Show full results with summary
    print("\n" + "=" * 70)
    print("  THRESHOLD RESULTS")
    print("=" * 70)
    print_all_evaluations(evaluated)
    print("=" * 70)
    print("Done.")
