# app/services/rag_service.py
"""
RAG service using ChromaDB directly — no LangChain dependency.

Embedding strategy:
  - Primary:  sentence-transformers (all-MiniLM-L6-v2) via chromadb's built-in
              SentenceTransformerEmbeddingFunction.
  - Fallback: chromadb's default embedding function (requires internet on first
              run to download the model).

The collection name is kept as "langchain" so it matches the existing
vector_db/chroma.sqlite3 that was shipped with the project.
"""
import os
import sys

_collection = None   # ChromaDB collection, loaded once at startup


def _load_collection():
    global _collection
    if _collection is not None:
        return _collection

    try:
        import chromadb
        from chromadb.utils import embedding_functions as ef

        persist_dir = "vector_db"
        if not os.path.exists(persist_dir):
            print("[RAG] vector_db folder not found — RAG disabled. Run /rag/seed first.")
            return None

        client = chromadb.PersistentClient(path=persist_dir)

        # Try sentence-transformers first (fast, local, no API key)
        try:
            embed_fn = ef.SentenceTransformerEmbeddingFunction(
                model_name="all-MiniLM-L6-v2"
            )
        except Exception:
            embed_fn = ef.DefaultEmbeddingFunction()

        # Use the existing "langchain" collection that ships in vector_db/
        _collection = client.get_or_create_collection(
            name="langchain",
            embedding_function=embed_fn,
            metadata={"hnsw:space": "cosine"},
        )
        count = _collection.count()
        print(f"[RAG] Loaded collection 'langchain' — {count} document(s).")
        if count == 0:
            print("[RAG] Collection is empty. Call GET /rag/seed to populate it.")
        return _collection

    except ImportError:
        print("[RAG] chromadb not installed — pip install chromadb sentence-transformers")
        return None
    except Exception as e:
        print(f"[RAG] Could not load vector store: {e}", file=sys.stderr)
        return None


# Load on module import (at startup)
_load_collection()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def seed_collection(documents: list[dict]) -> int:
    """
    Seed the ChromaDB collection.
    Each dict must have: id (str), text (str), and optional metadata (dict).
    Returns the number of documents added.
    """
    col = _load_collection()
    if col is None:
        raise RuntimeError("Vector store is not available.")

    ids   = [str(d["id"])   for d in documents]
    texts = [d["text"]      for d in documents]
    metas = [d.get("metadata", {}) for d in documents]

    col.upsert(ids=ids, documents=texts, metadatas=metas)
    return len(documents)


def get_answer(question: str) -> dict:
    col = _load_collection()
    if col is None or col.count() == 0:
        return {
            "answer": "RAG knowledge base is not set up yet. Visit /rag/seed to populate it.",
            "sources": [],
            "found": False,
        }

    results = col.query(
        query_texts=[question],
        n_results=min(3, col.count()),
        include=["documents", "distances"],
    )

    docs      = results.get("documents", [[]])[0]
    distances = results.get("distances", [[]])[0]

    if not docs:
        return {
            "answer": "No relevant solution found in the knowledge base.",
            "sources": [],
            "found": False,
        }

    # ChromaDB cosine distance: 0 = identical, 2 = opposite.
    # Keep only results with distance < 1.2 (reasonably relevant).
    filtered = [(d, dist) for d, dist in zip(docs, distances) if dist < 1.2]
    if not filtered:
        return {
            "answer": "No relevant solution found in the knowledge base.",
            "sources": [],
            "found": False,
        }

    best_answer = filtered[0][0]
    sources     = [d[:200] for d, _ in filtered]

    return {
        "answer": best_answer,
        "sources": sources,
        "found": True,
    }
