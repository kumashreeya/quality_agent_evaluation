"""
Test the Papers RAG pipeline.
Run after ingestion: python test_papers_rag.py
"""

import argparse
import time
from rag_papers import PapersRAG

TEST_QUERIES = [
    {
        "query": "security vulnerabilities in AI-generated code static analysis",
        "categories": ["security"],
        "expected_source_contains": "security",
        "label": "Security papers",
    },
    {
        "query": "code quality metrics maintainability readability",
        "categories": ["code_quality"],
        "expected_source_contains": "quality",
        "label": "Code quality papers",
    },
    {
        "query": "static analysis feedback loop improving LLM code",
        "categories": ["static_analysis"],
        "expected_source_contains": "static analysis",
        "label": "Static analysis papers",
    },
    {
        "query": "mutation testing fault detection test effectiveness",
        "categories": None,
        "expected_source_contains": "",
        "label": "Mutation testing (cross-category)",
    },
    {
        "query": "ISO 25010 software quality model evaluation",
        "categories": ["code_quality", "evaluation"],
        "expected_source_contains": "iso",
        "label": "ISO quality model",
    },
    {
        "query": "prompt engineering techniques for secure code generation",
        "categories": ["security"],
        "expected_source_contains": "prompt",
        "label": "Prompt engineering for security",
    },
    {
        "query": "code readability naming conventions complexity",
        "categories": ["readability", "code_quality"],
        "expected_source_contains": "",
        "label": "Readability (multi-category)",
    },
    {
        "query": "type annotation Python type hints",
        "categories": ["typing"],
        "expected_source_contains": "type annotation",
        "label": "Type annotation",
    },
    {
        "query": "comparing human-written and AI-generated code defects",
        "categories": None,
        "expected_source_contains": "human",
        "label": "Human vs AI code",
    },
    {
        "query": "cyclomatic complexity cognitive complexity code metrics",
        "categories": None,
        "expected_source_contains": "",
        "label": "Complexity metrics (no filter)",
    },
]


def run_tests(db_path: str):
    print("Loading Papers RAG pipeline...")
    rag = PapersRAG(db_path=db_path)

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
    print("RUNNING PAPERS RAG ACCURACY TESTS")
    print("=" * 75)

    for i, test in enumerate(TEST_QUERIES):
        start = time.time()
        results = rag.query(
            test["query"],
            top_k=5,
            categories=test["categories"],
        )
        elapsed = time.time() - start

        top_sources = [r["metadata"]["source"][:50] for r in results]
        expected = test["expected_source_contains"].lower()

        if expected:
            found = any(expected in src.lower() for src in top_sources)
        else:
            found = len(results) > 0

        status = "PASS" if found else "FAIL"
        if found:
            passed += 1
        else:
            failed += 1

        print(f"\n[{status}] Test {i+1}: {test['label']}")
        print(f"  Query:      {test['query']}")
        print(f"  Filter:     {test['categories']}")
        print(f"  Expected:   source contains '{test['expected_source_contains']}'")
        print(f"  Top sources: {top_sources[:3]}")
        if results:
            print(f"  Top score:  {results[0]['score']:.4f}")
        print(f"  Latency:    {elapsed:.2f}s")

    print("\n" + "=" * 75)
    print(f"RESULTS: {passed}/{total} passed, {failed}/{total} failed")
    print("=" * 75)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db-path", default="./chroma_papers_db")
    args = parser.parse_args()
    run_tests(args.db_path)
