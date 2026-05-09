# Guidelines RAG Pipeline

Hybrid retrieval (BM25 + dense) with cross-encoder reranking for the
quality agent's guideline documents.

## Stack

| Component       | Choice                                    | Size    |
|-----------------|-------------------------------------------|---------|
| Embedding       | `BAAI/bge-base-en-v1.5`                  | ~438 MB |
| Vector store    | ChromaDB (persistent)                     | on-disk |
| Sparse search   | `rank_bm25` (BM25Okapi)                  | <1 MB   |
| Reranker        | `cross-encoder/ms-marco-MiniLM-L-6-v2`   | ~80 MB  |
| PDF extraction  | `pymupdf4llm` (markdown-aware)            | minimal |

Total model memory: ~600 MB (leaves ~7 GB for Ollama/Qwen on M3 8GB)

## Setup

```bash
cd guidelines_rag/
pip install -r requirements.txt --break-system-packages
```

## Ingest guidelines

```bash
# Point to your guidelines directory with all 16 renamed PDFs
python rag_pipeline.py --ingest ~/Desktop/agents/quality_agent/guidelines/ --db-path ./chroma_guidelines_db
```

This will:
1. Parse all 16 PDFs to markdown
2. Chunk each (256 tokens, 25 overlap)
3. Tag chunks with category metadata (security/bandit/flake8/style/docstring/typing)
4. Store in ChromaDB (dense vectors) + BM25 index (sparse)
5. Print an ingestion report

## Test retrieval

```bash
# Run automated accuracy tests
python test_rag.py --db-path ./chroma_guidelines_db

# Manual queries
python rag_pipeline.py --query "SQL injection prevention" --categories security --db-path ./chroma_guidelines_db
python rag_pipeline.py --query "function naming conventions" --categories style --db-path ./chroma_guidelines_db
python rag_pipeline.py --query "hardcoded password" --categories security bandit --db-path ./chroma_guidelines_db

# No category filter (searches everything)
python rag_pipeline.py --query "how to write safe Python code" --db-path ./chroma_guidelines_db

# Stats
python rag_pipeline.py --stats --db-path ./chroma_guidelines_db
```

## Use in quality agent code

```python
from rag_pipeline import GuidelinesRAG

# Initialize (loads models + existing DB)
rag = GuidelinesRAG(db_path="./chroma_guidelines_db")

# Query with category filtering (for the quality agent)
results = rag.query(
    "hardcoded passwords and weak crypto",
    top_k=5,
    categories=["security", "bandit"]  # pre-filter by category
)

# Get formatted context string for LLM prompt injection
context = rag.query_for_context(
    "naming conventions and docstring format",
    top_k=5,
    categories=["style", "docstring"]
)
# → inject `context` into P2 guideline analysis prompt
```

## Category mapping

| Category    | Files                              | Use when              |
|-------------|------------------------------------|-----------------------|
| `security`  | 10 OWASP A01–A10 PDFs             | Security metrics      |
| `bandit`    | bandit.pdf                         | Bandit-specific rules |
| `flake8`    | flake8.pdf                         | Flake8 lint rules     |
| `style`     | google styleguide, PEP 8           | Naming/formatting     |
| `docstring` | PEP 257                            | Docstring checks      |
| `typing`    | PEP 484                            | Type hint checks      |

## How it works

1. **Dense retrieval**: ChromaDB with `bge-base-en-v1.5` embeddings (cosine similarity)
2. **Sparse retrieval**: BM25 over tokenized chunks (good for exact terms like "B105", "E501")
3. **Hybrid merge**: 60% dense + 40% BM25 scores (min-max normalized)
4. **Reranking**: `cross-encoder/ms-marco-MiniLM-L-6-v2` re-scores top-20 → returns top-5
5. **Category filter**: Applied at both dense and sparse retrieval stages for precision

## Force re-ingestion

```bash
python rag_pipeline.py --ingest ~/Desktop/agents/quality_agent/guidelines/ --force --db-path ./chroma_guidelines_db
```
