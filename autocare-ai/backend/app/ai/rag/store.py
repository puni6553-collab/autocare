"""ChromaDB vector store wrapper (Iterations 3 & 4)."""

from __future__ import annotations

import sys
import threading
from pathlib import Path

if __package__ in (None, ""):  # direct run: python store.py (any cwd)
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.core.config import settings
from app.ai.llm import embed_text, embed_texts

_lock = threading.Lock()
_collection = None


def get_collection():
    global _collection
    with _lock:
        if _collection is None:
            import chromadb

            client = chromadb.PersistentClient(path=str(settings.CHROMA_DIR))
            _collection = client.get_or_create_collection(
                name="autocare_docs", metadata={"hnsw:space": "cosine"}
            )
        return _collection


def reset_collection() -> None:
    global _collection
    with _lock:
        import chromadb

        client = chromadb.PersistentClient(path=str(settings.CHROMA_DIR))
        try:
            client.delete_collection("autocare_docs")
        except Exception:
            pass
        _collection = None


def add_chunks(
    ids: list[str],
    documents: list[str],
    metadatas: list[dict],
    embeddings: list[list[float]] | None = None,
) -> None:
    if not ids:
        return
    vectors = embeddings if embeddings is not None else embed_texts(documents)
    get_collection().add(ids=ids, documents=documents, metadatas=metadatas, embeddings=vectors)


def search(
    query: str,
    k: int = 5,
    where: dict | None = None,
) -> list[dict]:
    collection = get_collection()
    if collection.count() == 0:
        return []
    embedding = embed_text(query)
    kwargs: dict = {"query_embeddings": [embedding], "n_results": min(k, collection.count())}
    if where:
        kwargs["where"] = where
    try:
        results = collection.query(**kwargs)
    except Exception:
        return []
    out: list[dict] = []
    ids = results.get("ids", [[]])[0]
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]
    for i, doc in enumerate(docs):
        distance = dists[i] if i < len(dists) else 1.0
        meta = metas[i] or {}
        # Chroma cosine distance: 0 = identical, 1 = orthogonal.
        relevance = max(0.0, 1.0 - float(distance))
        out.append(
            {
                "id": ids[i],
                "text": doc,
                "metadata": meta,
                "score": round(relevance, 4),
            }
        )
    return out


def build_where(make: str | None, model: str | None, year: int | None) -> dict | None:
    conditions = []
    if make:
        conditions.append({"make": {"$eq": make.lower()}})
    if model:
        conditions.append({"model": {"$eq": model.lower()}})
    if year:
        conditions.append({"year": {"$eq": year}})
    if not conditions:
        return None
    if len(conditions) == 1:
        return conditions[0]
    return {"$and": conditions}


if __name__ == "__main__":
    collection = get_collection()
    print(f"collection={collection.name} count={collection.count()}")
