"""
Papers RAG Pipeline — Hybrid Retrieval + Cross-Encoder Reranking
=================================================================
Same stack as guidelines RAG, tuned for academic papers:
  - Larger chunks (512 tokens / 50 overlap) for dense academic prose
  - Category mapping by research theme
  - Same hybrid BM25 + dense + cross-encoder reranking

Usage:
  1. Ingest:  python rag_papers.py --ingest ./papers/
  2. Query:   python rag_papers.py --query "mutation testing for AI-generated code"
  3. In code:
       from rag_papers import PapersRAG
       rag = PapersRAG(db_path="./chroma_papers_db")
       rag.ingest_papers("./papers/")
       results = rag.query("static analysis feedback loop", top_k=5)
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
COLLECTION_NAME = "papers"

# Larger chunks for academic papers (dense prose, long sections)
CHUNK_SIZE = 1200         # ~512 tokens worth of characters
CHUNK_OVERLAP = 120       # ~50 tokens overlap

# Hybrid retrieval weights
BM25_WEIGHT = 0.4
DENSE_WEIGHT = 0.6

RETRIEVAL_TOP_K = 20
RERANK_TOP_K = 5

# ---------------------------------------------------------------------------
# Category mapping — maps filename substrings to research themes
# A paper can match multiple categories; first match wins
# ---------------------------------------------------------------------------

PAPER_CATEGORIES = [
    # (substring in filename, category)
    ("secure code agents", "security"),
    ("security weaknesses", "security"),
    ("secure code generation", "security"),
    ("security patching", "security"),
    ("prompting for security", "security"),
    ("retrieve, refine", "security"),
    ("retrieve refine", "security"),
    ("benchmarking prompt engineering", "security"),
    ("prompt patterns affect code quality", "code_quality"),
    ("quality assessment of chatgpt", "code_quality"),
    ("can llms generate higher quality", "code_quality"),
    ("clean code", "code_quality"),
    ("codequest", "code_quality"),
    ("coreresolving", "code_quality"),
    ("isoiec", "code_quality"),
    ("human-written vs", "code_quality"),
    ("speed at the cost", "code_quality"),
    ("readability and accessibility", "readability"),
    ("unlocking code simplicity", "readability"),
    ("code complexity", "readability"),
    ("static analysis as a feedback", "static_analysis"),
    ("static analysis for feedback", "static_analysis"),
    ("relationship between code metrics", "static_analysis"),
    ("leveraging static analysis", "static_analysis"),
    ("beyond functional correctness", "evaluation"),
    ("beyond correctness benchmarking", "evaluation"),
    ("causality-aided", "evaluation"),
    ("multi-dimensional", "evaluation"),
    ("automated extract method", "refactoring"),
    ("type annotation", "typing"),
]


logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# PDF → Markdown extraction
# ---------------------------------------------------------------------------

def extract_pdf_to_markdown(pdf_path: str) -> str:
    """Extract text from a PDF as markdown using pymupdf4llm."""
    try:
        import pymupdf4llm
        md_text = pymupdf4llm.to_markdown(pdf_path)
        return md_text
    except ImportError:
        log.warning("pymupdf4llm not installed, falling back to PyMuPDF")
        import pymupdf
        doc = pymupdf.open(pdf_path)
        text = "\n\n".join(page.get_text() for page in doc)
        doc.close()
        return text
    except Exception as e:
        log.warning(f"pymupdf4llm failed on {pdf_path}: {e}, falling back")
        import pymupdf
        doc = pymupdf.open(pdf_path)
        text = "\n\n".join(page.get_text() for page in doc)
        doc.close()
        return text


# ---------------------------------------------------------------------------
# Chunking (larger for academic papers)
# ---------------------------------------------------------------------------

def chunk_text(text: str, chunk_size: int = CHUNK_SIZE,
               chunk_overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into chunks respecting section boundaries."""
    separators = [
        "\n## ",      # markdown h2 (paper sections)
        "\n### ",     # markdown h3 (subsections)
        "\n#### ",    # markdown h4
        "\n\n",       # paragraph break
        "\n",         # line break
        ". ",         # sentence boundary
        " ",          # word boundary
    ]

    chunks = []
    _recursive_split(text, separators, chunk_size, chunk_overlap, chunks)
    return [c.strip() for c in chunks if c.strip() and len(c.strip()) > 50]


def _recursive_split(text: str, separators: list[str],
                     chunk_size: int, chunk_overlap: int,
                     result: list[str]):
    """Recursively split text, trying each separator in order."""
    if len(text) <= chunk_size:
        result.append(text)
        return

    sep = None
    for s in separators:
        if s in text:
            sep = s
            break

    if sep is None:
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
            if len(part) > chunk_size:
                _recursive_split(part, separators[1:], chunk_size,
                                 chunk_overlap, result)
                current_chunk = ""
            else:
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
    """Return metadata dict with category based on paper title."""
    stem = Path(filename).stem.lower()

    category = "general"
    for substring, cat in PAPER_CATEGORIES:
        if substring.lower() in stem:
            category = cat
            break

    # Create a short source name from the filename
    source = Path(filename).stem

    return {
        "category": category,
        "source": source,
    }


# ---------------------------------------------------------------------------
# BM25 index
# ---------------------------------------------------------------------------

class BM25Index:
    """Lightweight BM25 wrapper with persistence."""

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
        if self.corpus_tokens:
            self.bm25 = BM25Okapi(self.corpus_tokens)
            log.info(f"BM25 index built with {len(self.doc_ids)} documents")

    def query(self, query_text: str, top_k: int = RETRIEVAL_TOP_K,
              allowed_ids: Optional[set[str]] = None) -> list[tuple[str, float]]:
        if self.bm25 is None:
            return []

        tokens = query_text.lower().split()
        scores = self.bm25.get_scores(tokens)

        scored = list(zip(self.doc_ids, scores))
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

class PapersRAG:
    """Hybrid RAG pipeline for academic papers.

    Same architecture as GuidelinesRAG but with:
      - Larger chunks (512 tokens) for dense academic prose
      - Paper-specific category mapping by research theme
      - Minimum chunk length filter (skips short fragments)
    """

    def __init__(self, db_path: str = "./chroma_papers_db"):
        self.db_path = db_path
        self.bm25_path = os.path.join(db_path, "bm25_index.pkl")

        log.info(f"Loading embedding model: {EMBEDDING_MODEL}")
        self.embed_fn = SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL,
        )

        self.client = chromadb.PersistentClient(path=db_path)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=self.embed_fn,
            metadata={"hnsw:space": "cosine"},
        )

        self.bm25_index = BM25Index(self.bm25_path)
        self.bm25_index.load()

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

    def ingest_papers(self, papers_dir: str, force: bool = False):
        """Parse all PDFs, chunk, and store with category metadata."""
        papers_dir = Path(papers_dir)
        pdf_files = sorted(papers_dir.glob("*.pdf"))

        if not pdf_files:
            log.error(f"No PDF files found in {papers_dir}")
            return

        log.info(f"Found {len(pdf_files)} PDF files in {papers_dir}")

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

            text = extract_pdf_to_markdown(str(pdf_path))
            if not text.strip():
                log.warning(f"  Empty extraction for {pdf_path.name}, skipping")
                continue

            meta = resolve_category(pdf_path.name)

            chunks = chunk_text(text)
            log.info(f"  {pdf_path.name}: {len(chunks)} chunks "
                      f"(category={meta['category']})")

            ids = []
            documents = []
            metadatas = []

            for i, chunk in enumerate(chunks):
                # Create a safe chunk ID from filename
                safe_source = meta["source"][:80].replace(" ", "_")
                chunk_id = f"{safe_source}_chunk_{i:04d}"
                ids.append(chunk_id)
                documents.append(chunk)
                metadatas.append({
                    "category": meta["category"],
                    "source": meta["source"],
                    "chunk_index": i,
                })

                self.bm25_index.add(chunk_id, chunk)

            # Add to ChromaDB in batches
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
                "chunks": len(chunks),
                "chars": len(text),
            })

        self.bm25_index.build()
        self.bm25_index.save()

        log.info(f"\nIngestion complete: {total_chunks} total chunks "
                  f"from {len(pdf_files)} files")

        # Print report
        print("\n" + "=" * 75)
        print("INGESTION REPORT — PAPERS")
        print("=" * 75)
        print(f"{'File':<55} {'Category':<16} {'Chunks':>6}")
        print("-" * 75)
        for r in ingestion_report:
            name = r['file'][:53]
            print(f"{name:<55} {r['category']:<16} {r['chunks']:>6}")
        print("-" * 75)
        print(f"{'TOTAL':<55} {'':<16} {total_chunks:>6}")
        print("=" * 75)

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
        """Hybrid retrieval with optional category filtering and reranking."""

        if self.collection.count() == 0:
            log.warning("Collection is empty — run ingest_papers() first")
            return []

        retrieve_k = RETRIEVAL_TOP_K

        # Dense retrieval
        chroma_kwargs = {
            "query_texts": [query_text],
            "n_results": retrieve_k,
        }

        if categories:
            if len(categories) == 1:
                chroma_kwargs["where"] = {"category": categories[0]}
            else:
                chroma_kwargs["where"] = {
                    "$or": [{"category": c} for c in categories]
                }

        dense_results = self.collection.query(**chroma_kwargs)

        candidates = {}
        if dense_results and dense_results["ids"]:
            for i, chunk_id in enumerate(dense_results["ids"][0]):
                distance = dense_results["distances"][0][i] if dense_results["distances"] else 0
                score = 1.0 - distance
                candidates[chunk_id] = {
                    "id": chunk_id,
                    "text": dense_results["documents"][0][i],
                    "metadata": dense_results["metadatas"][0][i],
                    "dense_score": score,
                    "bm25_score": 0.0,
                }

        # Sparse retrieval
        allowed_ids = None
        if categories:
            filter_kwargs = {}
            if len(categories) == 1:
                filter_kwargs["where"] = {"category": categories[0]}
            else:
                filter_kwargs["where"] = {
                    "$or": [{"category": c} for c in categories]
                }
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
                    pass

        if not candidates:
            log.warning("No results found")
            return []

        # Normalize and combine
        all_items = list(candidates.values())

        dense_scores = [c["dense_score"] for c in all_items]
        bm25_scores = [c["bm25_score"] for c in all_items]

        dense_min, dense_max = min(dense_scores), max(dense_scores)
        bm25_min, bm25_max = min(bm25_scores), max(bm25_scores)

        for c in all_items:
            d_norm = ((c["dense_score"] - dense_min) / (dense_max - dense_min)
                      if dense_max > dense_min else 0.5)
            b_norm = ((c["bm25_score"] - bm25_min) / (bm25_max - bm25_min)
                      if bm25_max > bm25_min else 0.5)
            c["hybrid_score"] = DENSE_WEIGHT * d_norm + BM25_WEIGHT * b_norm

        all_items.sort(key=lambda x: x["hybrid_score"], reverse=True)
        rerank_candidates = all_items[:retrieve_k]

        # Cross-encoder reranking
        if use_reranker and len(rerank_candidates) > 1:
            pairs = [(query_text, c["text"]) for c in rerank_candidates]
            rerank_scores = self.reranker.predict(pairs)
            for i, c in enumerate(rerank_candidates):
                c["rerank_score"] = float(rerank_scores[i])
            rerank_candidates.sort(key=lambda x: x["rerank_score"], reverse=True)
        else:
            for c in rerank_candidates:
                c["rerank_score"] = c["hybrid_score"]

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

    def query_for_context(self, query_text: str, top_k: int = RERANK_TOP_K,
                          categories: Optional[list[str]] = None) -> str:
        """Query and return formatted context for LLM prompt injection.
        Also logs full retrieval details for every chunk — source paper,
        category, all 4 scores (dense, bm25, hybrid, rerank), and a text preview.
        This log is critical for thesis defensibility: it proves which papers
        were retrieved for each query and why."""
        results = self.query(query_text, top_k=top_k, categories=categories)

        if not results:
            return "No relevant papers found."

        # ── RETRIEVAL LOG — prints ALL chunks with full scoring details ──
        # This is the evidence that the right papers were selected.
        # Without this, you cannot verify RAG quality per-query.
        log.info(f"{'='*70}")
        log.info(f"PAPERS RAG RETRIEVAL LOG — {len(results)} chunks returned")
        log.info(f"Query: {query_text[:100]}{'...' if len(query_text) > 100 else ''}")
        log.info(f"{'='*70}")
        for i, r in enumerate(results):
            source = r['metadata'].get('source', '?')
            category = r['metadata'].get('category', '?')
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
            log.info(f"         Paper: {source}")
            log.info(f"         Category: {category}")
            log.info(f"         Preview: {preview}...")
            log.info(f"         Chunk ID: {r.get('id', '?')}")
            log.info(f"  {'-'*66}")
        log.info(f"{'='*70}")

        context_parts = []
        for r in results:
            header = (f"[Paper: {r['metadata']['source']} | "
                      f"Category: {r['metadata']['category']}]")
            context_parts.append(f"{header}\n{r['text']}")

        return "\n\n---\n\n".join(context_parts)

    def stats(self) -> dict:
        count = self.collection.count()
        bm25_count = len(self.bm25_index.doc_ids)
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
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Papers RAG Pipeline")
    parser.add_argument("--ingest", type=str,
                        help="Path to papers directory to ingest")
    parser.add_argument("--query", type=str,
                        help="Query string to search")
    parser.add_argument("--categories", type=str, nargs="*",
                        help="Category filter (e.g., security code_quality)")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--db-path", type=str, default="./chroma_papers_db")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--stats", action="store_true")
    parser.add_argument("--no-rerank", action="store_true")

    args = parser.parse_args()
    rag = PapersRAG(db_path=args.db_path)

    if args.ingest:
        rag.ingest_papers(args.ingest, force=args.force)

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
                  f"Source: {r['metadata']['source'][:50]} | "
                  f"Category: {r['metadata']['category']}")
            print(f"    {r['text'][:200]}...")


if __name__ == "__main__":
    main()
