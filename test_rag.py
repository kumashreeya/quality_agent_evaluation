"""
Test the Guidelines RAG pipeline with queries across all categories.
Run after ingestion:
  python test_rag.py --db-path ./chroma_guidelines_db
"""

import argparse
import time
from rag_pipeline import GuidelinesRAG

# Test queries designed to hit each category
TEST_QUERIES = [
    # Security (OWASP)
    {
        "query": "How to prevent SQL injection attacks",
        "categories": ["security"],
        "expected_source_contains": "owasp_a05",
        "label": "OWASP Injection",
    },
    {
        "query": "broken access control path traversal",
        "categories": ["security"],
        "expected_source_contains": "owasp_a01",
        "label": "OWASP Access Control",
    },
    {
        "query": "cryptographic failures weak hashing",
        "categories": ["security"],
        "expected_source_contains": "owasp_a04",
        "label": "OWASP Crypto",
    },
    # Bandit
    {
        "query": "hardcoded password detection security",
        "categories": ["bandit"],
        "expected_source_contains": "bandit",
        "label": "Bandit hardcoded passwords",
    },
    {
        "query": "subprocess shell injection risk",
        "categories": ["bandit"],
        "expected_source_contains": "bandit",
        "label": "Bandit subprocess",
    },
    # Flake8
    {
        "query": "line length whitespace formatting",
        "categories": ["flake8"],
        "expected_source_contains": "flake8",
        "label": "Flake8 formatting",
    },
    # Style
    {
        "query": "function naming conventions snake_case",
        "categories": ["style"],
        "expected_source_contains": "pep8",
        "label": "PEP8 naming",
    },
    {
        "query": "import ordering and grouping",
        "categories": ["style"],
        "expected_source_contains": "",
        "label": "Import style",
    },
    # Docstring
    {
        "query": "docstring format one-line vs multi-line",
        "categories": ["docstring"],
        "expected_source_contains": "pep257",
        "label": "PEP257 docstrings",
    },
    # Typing
    {
        "query": "type hints function annotations return type",
        "categories": ["typing"],
        "expected_source_contains": "pep484",
        "label": "PEP484 type hints",
    },
    # Tool docs
    {
        "query": "radon cyclomatic complexity command line usage",
        "categories": ["tool_docs"],
        "expected_source_contains": "tool_radon",
        "label": "Radon tool docs",
    },
    {
        "query": "pylint message codes error warning convention",
        "categories": ["tool_docs"],
        "expected_source_contains": "tool_pylint",
        "label": "Pylint tool docs",
    },
    {
        "query": "mypy type checking error codes",
        "categories": ["tool_docs"],
        "expected_source_contains": "tool_mypy",
        "label": "Mypy tool docs",
    },
    {
        "query": "semgrep security audit rules",
        "categories": ["tool_docs"],
        "expected_source_contains": "tool_semgrep",
        "label": "Semgrep tool docs",
    },
    # Cross-category (no filter)
    {
        "query": "how to write secure and well-documented Python functions",
        "categories": None,
        "expected_source_contains": "",
        "label": "Cross-category (no filter)",
    },
]


def run_tests(db_path: str):
    print("Loading RAG pipeline...")
    rag = GuidelinesRAG(db_path=db_path)

    stats = rag.stats()
    print(f"\nCollection: {stats['total_chunks']} chunks, "
          f"{stats['bm25_documents']} BM25 docs")
    print(f"Categories: {stats['categories']}\n")

    if stats["total_chunks"] == 0:
        print("ERROR: Collection is empty! Run ingestion first.")
        return

    passed = 0
    failed = 0
    total = len(TEST_QUERIES)

    print("=" * 75)
    print("RUNNING RAG ACCURACY TESTS")
    print("=" * 75)

    for i, test in enumerate(TEST_QUERIES):
        start = time.time()
        results = rag.query(
            test["query"],
            top_k=5,
            categories=test["categories"],
        )
        elapsed = time.time() - start

        # Check if expected source appears in top results
        top_sources = [r["metadata"]["source"] for r in results]
        expected = test["expected_source_contains"]

        if expected:
            found = any(expected in src for src in top_sources)
        else:
            found = len(results) > 0  # just check we got results

        status = "PASS" if found else "FAIL"
        if found:
            passed += 1
        else:
            failed += 1

        print(f"\n[{status}] Test {i+1}: {test['label']}")
        print(f"  Query:      {test['query']}")
        print(f"  Filter:     {test['categories']}")
        print(f"  Expected:   source contains '{expected}'")
        print(f"  Top sources: {top_sources[:3]}")
        print(f"  Top score:  {results[0]['score']:.4f}" if results else "  No results")
        print(f"  Latency:    {elapsed:.2f}s")

        if not found and results:
            print(f"  Top result: {results[0]['text'][:150]}...")

    print("\n" + "=" * 75)
    print(f"RESULTS: {passed}/{total} passed, {failed}/{total} failed")
    print("=" * 75)

    # Also test query_for_context (the method the quality agent will use)
    print("\n\nSample context output (what gets injected into LLM prompt):")
    print("-" * 60)
    context = rag.query_for_context(
        "hardcoded passwords and secrets in code",
        top_k=3,
        categories=["security", "bandit"]
    )
    print(context[:800])
    print("..." if len(context) > 800 else "")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db-path", default="./chroma_guidelines_db")
    args = parser.parse_args()
    run_tests(args.db_path)
