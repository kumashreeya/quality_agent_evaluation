"""
Guidelines RAG Pipeline — Hybrid Retrieval + Cross-Encoder Reranking
=====================================================================
Stack:
  - Embedding:  BAAI/bge-base-en-v1.5  (768-dim, ~438 MB)
  - Vector DB:  ChromaDB (persistent, on-disk)
  - Sparse:     rank_bm25 (BM25Okapi)
  - Reranker:   cross-encoder/ms-marco-MiniLM-L-6-v2  (~80 MB)
  - PDF parse:  pymupdf4llm  (markdown-aware extraction)
  - Chunking:   RecursiveCharacterTextSplitter (256 tokens / 25 overlap)

Usage:
  1. Ingest:  python rag_pipeline.py --ingest /path/to/guidelines/
  2. Query:   python rag_pipeline.py --query "How should I handle SQL injection?"
  3. In code:
       from rag_pipeline import GuidelinesRAG
       rag = GuidelinesRAG(db_path="./chroma_guidelines_db")
       rag.ingest_guidelines("/path/to/guidelines/")
       results = rag.query("naming conventions for functions", top_k=5)
"""

import os
import json
import pickle
import logging
import argparse
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from sentence_transformers import CrossEncoder
from rank_bm25 import BM25Okapi

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

EMBEDDING_MODEL = "BAAI/bge-base-en-v1.5"
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
COLLECTION_NAME = "guidelines"

# Chunk sizes tuned for guideline docs (short, rule-based content)
CHUNK_SIZE = 600          # ~256 tokens worth of characters
CHUNK_OVERLAP = 60        # ~25 tokens overlap

# Hybrid retrieval weights  (must sum to 1.0)
BM25_WEIGHT = 0.4
DENSE_WEIGHT = 0.6

# How many candidates to pull before reranking
RETRIEVAL_TOP_K = 20
# Final results after reranking
RERANK_TOP_K = 5

# ---------------------------------------------------------------------------
# Category mapping — maps filename prefixes to metadata categories
# This lets the quality agent pre-filter by category when it knows
# which metric domain it needs (e.g., security, style, typing)
# ---------------------------------------------------------------------------

CATEGORY_MAP = {
    "owasp_a01": "security",
    "owasp_a02": "security",
    "owasp_a03": "security",
    "owasp_a04": "security",
    "owasp_a05": "security",
    "owasp_a06": "security",
    "owasp_a07": "security",
    "owasp_a08": "security",
    "owasp_a09": "security",
    "owasp_a10": "security",
    "bandit":    "bandit",
    "flake8":    "flake8",
    "python_google_styleguide": "style",
    "python_pep8":   "style",
    "python_pep257": "docstring",
    "python_pep484": "typing",
    "tool_radon":           "tool_docs",
    "tool_complexipy":      "tool_docs",
    "tool_pylint":          "tool_docs",
    "tool_ruff":            "tool_docs",
    "tool_vulture":         "tool_docs",
    "tool_mypy":            "tool_docs",
    "tool_interrogate":     "tool_docs",
    "tool_semgrep":         "tool_docs",
    "tool_detect_secrets":  "tool_docs",
    "tool_pip_audit":       "tool_docs",
}

# Sub-categories for OWASP (more granular filtering)
OWASP_SUBCATEGORY = {
    "owasp_a01": "broken_access_control",
    "owasp_a02": "security_misconfiguration",
    "owasp_a03": "supply_chain",
    "owasp_a04": "cryptographic_failures",
    "owasp_a05": "injection",
    "owasp_a06": "insecure_design",
    "owasp_a07": "authentication",
    "owasp_a08": "data_integrity",
    "owasp_a09": "logging_monitoring",
    "owasp_a10": "exception_handling",
}

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# PDF → Markdown extraction
# ---------------------------------------------------------------------------

def extract_pdf_to_markdown(pdf_path: str) -> str:
    """Extract text from a PDF as markdown using pymupdf4llm.
    Falls back to raw PyMuPDF text if pymupdf4llm fails."""
    try:
        import pymupdf4llm
        md_text = pymupdf4llm.to_markdown(pdf_path)
        return md_text
    except ImportError:
        log.warning("pymupdf4llm not installed, falling back to PyMuPDF raw text")
        import pymupdf
        doc = pymupdf.open(pdf_path)
        text = "\n\n".join(page.get_text() for page in doc)
        doc.close()
        return text
    except Exception as e:
        log.warning(f"pymupdf4llm failed on {pdf_path}: {e}, falling back to PyMuPDF")
        import pymupdf
        doc = pymupdf.open(pdf_path)
        text = "\n\n".join(page.get_text() for page in doc)
        doc.close()
        return text


# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------

def chunk_text(text: str, chunk_size: int = CHUNK_SIZE,
               chunk_overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into chunks using recursive character splitting.
    Splits on markdown headers first, then paragraphs, then sentences."""

    separators = [
        "\n## ",      # markdown h2
        "\n### ",     # markdown h3
        "\n#### ",    # markdown h4
        "\n\n",       # paragraph break
        "\n",         # line break
        ". ",         # sentence boundary
        " ",          # word boundary
    ]

    chunks = []
    _recursive_split(text, separators, chunk_size, chunk_overlap, chunks)
    return [c.strip() for c in chunks if c.strip()]


def _recursive_split(text: str, separators: list[str],
                     chunk_size: int, chunk_overlap: int,
                     result: list[str]):
    """Recursively split text, trying each separator in order."""
    if len(text) <= chunk_size:
        result.append(text)
        return

    # Find the first separator that actually appears in the text
    sep = None
    for s in separators:
        if s in text:
            sep = s
            break

    if sep is None:
        # No separator found — hard split by chunk_size
        for i in range(0, len(text), chunk_size - chunk_overlap):
            result.append(text[i:i + chunk_size])
        return

    parts = text.split(sep)
    current_chunk = ""

    for part in parts:
        candidate = current_chunk + sep + part if current_chunk else part

        if len(candidate) <= chunk_size:
            current_chunk = candidate
        else:
            if current_chunk:
                result.append(current_chunk)
            # If a single part is bigger than chunk_size, recurse deeper
            if len(part) > chunk_size:
                _recursive_split(part, separators[1:], chunk_size, chunk_overlap, result)
                current_chunk = ""
            else:
                # Start new chunk with overlap from end of previous
                if current_chunk and chunk_overlap > 0:
                    overlap_text = current_chunk[-chunk_overlap:]
                    current_chunk = overlap_text + sep + part
                else:
                    current_chunk = part

    if current_chunk:
        result.append(current_chunk)


# ---------------------------------------------------------------------------
# Filename → category resolver
# ---------------------------------------------------------------------------

def resolve_category(filename: str) -> dict:
    """Return metadata dict with 'category' and optionally 'subcategory'
    based on the PDF filename."""
    stem = Path(filename).stem.lower()

    category = "general"
    subcategory = ""
    source = stem

    for prefix, cat in CATEGORY_MAP.items():
        if stem.startswith(prefix):
            category = cat
            break

    if stem in OWASP_SUBCATEGORY:
        subcategory = OWASP_SUBCATEGORY[stem]

    return {
        "category": category,
        "subcategory": subcategory,
        "source": source,
    }


# ---------------------------------------------------------------------------
# BM25 index (persisted alongside ChromaDB)
# ---------------------------------------------------------------------------

class BM25Index:
    """Lightweight wrapper around rank_bm25 with persistence."""

    def __init__(self, save_path: str):
        self.save_path = save_path
        self.corpus_tokens: list[list[str]] = []
        self.doc_ids: list[str] = []
        self.bm25: Optional[BM25Okapi] = None

    def add(self, doc_id: str, text: str):
        tokens = text.lower().split()
        self.corpus_tokens.append(tokens)
        self.doc_ids.append(doc_id)

    def build(self):
        """Build the BM25 index from accumulated documents."""
        if self.corpus_tokens:
            self.bm25 = BM25Okapi(self.corpus_tokens)
            log.info(f"BM25 index built with {len(self.doc_ids)} documents")

    def query(self, query_text: str, top_k: int = RETRIEVAL_TOP_K,
              allowed_ids: Optional[set[str]] = None) -> list[tuple[str, float]]:
        """Return (doc_id, score) pairs sorted by BM25 score."""
        if self.bm25 is None:
            return []

        tokens = query_text.lower().split()
        scores = self.bm25.get_scores(tokens)

        scored = list(zip(self.doc_ids, scores))

        # Apply category filter if provided
        if allowed_ids is not None:
            scored = [(did, s) for did, s in scored if did in allowed_ids]

        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def save(self):
        data = {
            "corpus_tokens": self.corpus_tokens,
            "doc_ids": self.doc_ids,
        }
        with open(self.save_path, "wb") as f:
            pickle.dump(data, f)
        log.info(f"BM25 index saved to {self.save_path}")

    def load(self):
        if os.path.exists(self.save_path):
            with open(self.save_path, "rb") as f:
                data = pickle.load(f)
            self.corpus_tokens = data["corpus_tokens"]
            self.doc_ids = data["doc_ids"]
            self.build()
            log.info(f"BM25 index loaded ({len(self.doc_ids)} documents)")
            return True
        return False


# ---------------------------------------------------------------------------
# Main RAG class
# ---------------------------------------------------------------------------

class GuidelinesRAG:
    """Hybrid RAG pipeline for guideline documents.

    Combines:
      1. Dense retrieval (ChromaDB + bge-base-en-v1.5)
      2. Sparse retrieval (BM25)
      3. Cross-encoder reranking

    Supports metadata-based category filtering for precision.
    """

    def __init__(self, db_path: str = "./chroma_guidelines_db"):
        self.db_path = db_path
        self.bm25_path = os.path.join(db_path, "bm25_index.pkl")

        # Embedding function (shared by ingest + query)
        log.info(f"Loading embedding model: {EMBEDDING_MODEL}")
        self.embed_fn = SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL,
            # bge models need the "Represent this sentence:" prefix for queries
            # but ChromaDB's wrapper handles this automatically
        )

        # ChromaDB persistent client
        self.client = chromadb.PersistentClient(path=db_path)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=self.embed_fn,
            metadata={"hnsw:space": "cosine"},  # cosine similarity
        )

        # BM25 index
        self.bm25_index = BM25Index(self.bm25_path)
        self.bm25_index.load()  # load if exists

        # Cross-encoder reranker (lazy-loaded on first query)
        self._reranker = None

    @property
    def reranker(self) -> CrossEncoder:
        if self._reranker is None:
            log.info(f"Loading reranker: {RERANKER_MODEL}")
            self._reranker = CrossEncoder(RERANKER_MODEL)
        return self._reranker

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------

    def ingest_guidelines(self, guidelines_dir: str, force: bool = False):
        """Parse all PDFs in the directory, chunk them, and store in
        ChromaDB + BM25 index with category metadata.

        Args:
            guidelines_dir: Path to directory containing guideline PDFs
            force: If True, delete existing collection and re-ingest
        """
        guidelines_dir = Path(guidelines_dir)
        pdf_files = sorted(guidelines_dir.glob("*.pdf"))

        if not pdf_files:
            log.error(f"No PDF files found in {guidelines_dir}")
            return

        log.info(f"Found {len(pdf_files)} PDF files in {guidelines_dir}")

        # Check if already ingested
        existing_count = self.collection.count()
        if existing_count > 0 and not force:
            log.info(f"Collection already has {existing_count} chunks. "
                      f"Use force=True to re-ingest.")
            return

        if force and existing_count > 0:
            log.info("Force re-ingesting — deleting existing collection")
            self.client.delete_collection(COLLECTION_NAME)
            self.collection = self.client.get_or_create_collection(
                name=COLLECTION_NAME,
                embedding_function=self.embed_fn,
                metadata={"hnsw:space": "cosine"},
            )
            self.bm25_index = BM25Index(self.bm25_path)

        total_chunks = 0
        ingestion_report = []

        for pdf_path in pdf_files:
            log.info(f"Processing: {pdf_path.name}")

            # 1. Extract text as markdown
            text = extract_pdf_to_markdown(str(pdf_path))
            if not text.strip():
                log.warning(f"  Empty extraction for {pdf_path.name}, skipping")
                continue

            # 2. Resolve category metadata
            meta = resolve_category(pdf_path.name)

            # 3. Chunk
            chunks = chunk_text(text)
            log.info(f"  {pdf_path.name}: {len(chunks)} chunks "
                      f"(category={meta['category']})")

            # 4. Prepare IDs, documents, metadatas for ChromaDB
            ids = []
            documents = []
            metadatas = []

            for i, chunk in enumerate(chunks):
                chunk_id = f"{meta['source']}_chunk_{i:04d}"
                ids.append(chunk_id)
                documents.append(chunk)
                metadatas.append({
                    "category": meta["category"],
                    "subcategory": meta["subcategory"],
                    "source": meta["source"],
                    "chunk_index": i,
                })

                # Also add to BM25 index
                self.bm25_index.add(chunk_id, chunk)

            # 5. Add to ChromaDB in batches (ChromaDB has a batch limit)
            batch_size = 100
            for start in range(0, len(ids), batch_size):
                end = start + batch_size
                self.collection.add(
                    ids=ids[start:end],
                    documents=documents[start:end],
                    metadatas=metadatas[start:end],
                )

            total_chunks += len(chunks)
            ingestion_report.append({
                "file": pdf_path.name,
                "category": meta["category"],
                "subcategory": meta["subcategory"],
                "chunks": len(chunks),
                "chars": len(text),
            })

        # 6. Build and save BM25 index
        self.bm25_index.build()
        self.bm25_index.save()

        log.info(f"\nIngestion complete: {total_chunks} total chunks "
                  f"from {len(pdf_files)} files")

        # Print ingestion report
        print("\n" + "=" * 65)
        print("INGESTION REPORT")
        print("=" * 65)
        print(f"{'File':<45} {'Category':<12} {'Chunks':>6}")
        print("-" * 65)
        for r in ingestion_report:
            print(f"{r['file']:<45} {r['category']:<12} {r['chunks']:>6}")
        print("-" * 65)
        print(f"{'TOTAL':<45} {'':<12} {total_chunks:>6}")
        print("=" * 65)

        # Save report as JSON
        report_path = os.path.join(self.db_path, "ingestion_report.json")
        with open(report_path, "w") as f:
            json.dump(ingestion_report, f, indent=2)
        log.info(f"Report saved to {report_path}")

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def query(self, query_text: str, top_k: int = RERANK_TOP_K,
              categories: Optional[list[str]] = None,
              use_reranker: bool = True) -> list[dict]:
        """Hybrid retrieval with optional category filtering and reranking.

        Args:
            query_text:  The natural language query
            top_k:       Number of final results to return
            categories:  Optional list of categories to filter by
                         (e.g., ["security", "bandit"] for security queries)
            use_reranker: Whether to apply cross-encoder reranking

        Returns:
            List of dicts with keys: id, text, metadata, score
        """
        if self.collection.count() == 0:
            log.warning("Collection is empty — run ingest_guidelines() first")
            return []

        retrieve_k = RETRIEVAL_TOP_K

        # ----- Dense retrieval (ChromaDB) -----
        chroma_kwargs = {
            "query_texts": [query_text],
            "n_results": retrieve_k,
        }

        # Apply category filter
        if categories:
            if len(categories) == 1:
                chroma_kwargs["where"] = {"category": categories[0]}
            else:
                chroma_kwargs["where"] = {
                    "$or": [{"category": c} for c in categories]
                }

        dense_results = self.collection.query(**chroma_kwargs)

        # Build a dict: chunk_id → {text, metadata, dense_score}
        candidates = {}
        if dense_results and dense_results["ids"]:
            for i, chunk_id in enumerate(dense_results["ids"][0]):
                # ChromaDB returns distances; for cosine, score = 1 - distance
                distance = dense_results["distances"][0][i] if dense_results["distances"] else 0
                score = 1.0 - distance
                candidates[chunk_id] = {
                    "id": chunk_id,
                    "text": dense_results["documents"][0][i],
                    "metadata": dense_results["metadatas"][0][i],
                    "dense_score": score,
                    "bm25_score": 0.0,
                }

        # ----- Sparse retrieval (BM25) -----
        # If categories are set, only consider chunks in those categories
        allowed_ids = None
        if categories:
            # Get all IDs matching the category filter from ChromaDB
            filter_kwargs = {}
            if len(categories) == 1:
                filter_kwargs["where"] = {"category": categories[0]}
            else:
                filter_kwargs["where"] = {
                    "$or": [{"category": c} for c in categories]
                }
            # Get all matching IDs (up to a reasonable limit)
            all_matching = self.collection.get(**filter_kwargs)
            if all_matching and all_matching["ids"]:
                allowed_ids = set(all_matching["ids"])

        bm25_results = self.bm25_index.query(
            query_text, top_k=retrieve_k, allowed_ids=allowed_ids
        )

        for chunk_id, bm25_score in bm25_results:
            if chunk_id in candidates:
                candidates[chunk_id]["bm25_score"] = bm25_score
            else:
                # BM25 found it but dense didn't — fetch from ChromaDB
                try:
                    fetched = self.collection.get(ids=[chunk_id])
                    if fetched and fetched["ids"]:
                        candidates[chunk_id] = {
                            "id": chunk_id,
                            "text": fetched["documents"][0],
                            "metadata": fetched["metadatas"][0],
                            "dense_score": 0.0,
                            "bm25_score": bm25_score,
                        }
                except Exception:
                    pass  # skip if not found

        if not candidates:
            log.warning("No results found")
            return []

        # ----- Normalize and combine scores -----
        # Min-max normalize each score type
        all_items = list(candidates.values())

        dense_scores = [c["dense_score"] for c in all_items]
        bm25_scores = [c["bm25_score"] for c in all_items]

        dense_min, dense_max = min(dense_scores), max(dense_scores)
        bm25_min, bm25_max = min(bm25_scores), max(bm25_scores)

        for c in all_items:
            # Normalize to [0, 1]
            d_norm = ((c["dense_score"] - dense_min) / (dense_max - dense_min)
                      if dense_max > dense_min else 0.5)
            b_norm = ((c["bm25_score"] - bm25_min) / (bm25_max - bm25_min)
                      if bm25_max > bm25_min else 0.5)

            c["hybrid_score"] = DENSE_WEIGHT * d_norm + BM25_WEIGHT * b_norm

        # Sort by hybrid score
        all_items.sort(key=lambda x: x["hybrid_score"], reverse=True)

        # Take top candidates for reranking
        rerank_candidates = all_items[:retrieve_k]

        # ----- Cross-encoder reranking -----
        if use_reranker and len(rerank_candidates) > 1:
            pairs = [(query_text, c["text"]) for c in rerank_candidates]
            rerank_scores = self.reranker.predict(pairs)

            for i, c in enumerate(rerank_candidates):
                c["rerank_score"] = float(rerank_scores[i])

            rerank_candidates.sort(key=lambda x: x["rerank_score"], reverse=True)
        else:
            for c in rerank_candidates:
                c["rerank_score"] = c["hybrid_score"]

        # ----- Return final top_k results -----
        results = []
        for c in rerank_candidates[:top_k]:
            results.append({
                "id": c["id"],
                "text": c["text"],
                "metadata": c["metadata"],
                "score": c.get("rerank_score", c["hybrid_score"]),
                "scores_detail": {
                    "dense": c["dense_score"],
                    "bm25": c["bm25_score"],
                    "hybrid": c["hybrid_score"],
                    "rerank": c.get("rerank_score", None),
                },
            })

        return results

    # ------------------------------------------------------------------
    # Convenience: format results for LLM context
    # ------------------------------------------------------------------

    def query_for_context(self, query_text: str, top_k: int = RERANK_TOP_K,
                          categories: Optional[list[str]] = None) -> str:
        """Query and return results formatted as a context string
        suitable for injection into an LLM prompt.
        Also logs full retrieval details for every chunk — source document,
        category, all 4 scores (dense, bm25, hybrid, rerank), and a text preview.
        This log is critical for thesis defensibility: it proves which guidelines
        were retrieved for each query and why."""
        results = self.query(query_text, top_k=top_k, categories=categories)

        if not results:
            return "No relevant guidelines found."

        # ── RETRIEVAL LOG — prints ALL chunks with full scoring details ──
        # This is the evidence that the right guidelines were selected.
        # Without this, you cannot verify RAG quality per-query.
        log.info(f"{'='*70}")
        log.info(f"GUIDELINES RAG RETRIEVAL LOG — {len(results)} chunks returned")
        log.info(f"Query: {query_text[:100]}{'...' if len(query_text) > 100 else ''}")
        log.info(f"{'='*70}")
        for i, r in enumerate(results):
            source = r['metadata'].get('source', '?')
            category = r['metadata'].get('category', '?')
            subcategory = r['metadata'].get('subcategory', '')
            scores = r.get('scores_detail', {})
            dense = scores.get('dense', 0)
            bm25 = scores.get('bm25', 0)
            hybrid = scores.get('hybrid', 0)
            rerank = scores.get('rerank', 0)
            # Show first 150 chars of the chunk text as preview
            preview = r['text'][:150].replace('\n', ' ')
            log.info(
                f"  [{i+1}/{len(results)}] rerank={rerank:.4f} | hybrid={hybrid:.4f} | "
                f"dense={dense:.4f} | bm25={bm25:.4f}"
            )
            log.info(f"         Source: {source}")
            log.info(f"         Category: {category}"
                     f"{f' / {subcategory}' if subcategory else ''}")
            log.info(f"         Preview: {preview}...")
            log.info(f"         Chunk ID: {r.get('id', '?')}")
            log.info(f"  {'-'*66}")
        log.info(f"{'='*70}")

        context_parts = []
        for r in results:
            header = (f"[Source: {r['metadata']['source']} | "
                      f"Category: {r['metadata']['category']}]")
            context_parts.append(f"{header}\n{r['text']}")

        return "\n\n---\n\n".join(context_parts)

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def stats(self) -> dict:
        """Return basic stats about the ingested collection."""
        count = self.collection.count()
        bm25_count = len(self.bm25_index.doc_ids)

        # Get category distribution
        categories = {}
        if count > 0:
            all_meta = self.collection.get()
            for m in all_meta["metadatas"]:
                cat = m.get("category", "unknown")
                categories[cat] = categories.get(cat, 0) + 1

        return {
            "total_chunks": count,
            "bm25_documents": bm25_count,
            "categories": categories,
        }


# ---------------------------------------------------------------------------
# CLI interface
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Guidelines RAG Pipeline")
    parser.add_argument("--ingest", type=str,
                        help="Path to guidelines directory to ingest")
    parser.add_argument("--query", type=str,
                        help="Query string to search")
    parser.add_argument("--categories", type=str, nargs="*",
                        help="Category filter (e.g., security style bandit)")
    parser.add_argument("--top-k", type=int, default=5,
                        help="Number of results to return")
    parser.add_argument("--db-path", type=str, default="./chroma_guidelines_db",
                        help="Path to ChromaDB database")
    parser.add_argument("--force", action="store_true",
                        help="Force re-ingestion even if data exists")
    parser.add_argument("--stats", action="store_true",
                        help="Print collection statistics")
    parser.add_argument("--no-rerank", action="store_true",
                        help="Disable cross-encoder reranking")

    args = parser.parse_args()

    rag = GuidelinesRAG(db_path=args.db_path)

    if args.ingest:
        rag.ingest_guidelines(args.ingest, force=args.force)

    if args.stats:
        s = rag.stats()
        print(f"\nCollection stats:")
        print(f"  Total chunks:    {s['total_chunks']}")
        print(f"  BM25 documents:  {s['bm25_documents']}")
        print(f"  Categories:")
        for cat, count in sorted(s["categories"].items()):
            print(f"    {cat}: {count}")

    if args.query:
        print(f"\nQuery: {args.query}")
        if args.categories:
            print(f"Filter: {args.categories}")
        print("-" * 60)

        results = rag.query(
            args.query,
            top_k=args.top_k,
            categories=args.categories,
            use_reranker=not args.no_rerank,
        )

        for i, r in enumerate(results):
            print(f"\n[{i+1}] Score: {r['score']:.4f} | "
                  f"Source: {r['metadata']['source']} | "
                  f"Category: {r['metadata']['category']}")
            print(f"    {r['text'][:200]}...")
            print(f"    Scores: dense={r['scores_detail']['dense']:.3f} "
                  f"bm25={r['scores_detail']['bm25']:.3f} "
                  f"hybrid={r['scores_detail']['hybrid']:.3f} "
                  f"rerank={r['scores_detail']['rerank']:.4f}")


if __name__ == "__main__":
    main()
