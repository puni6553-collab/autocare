"""In-memory BM25 keyword index built from document_chunks (Iteration 4)."""

from __future__ import annotations

import threading

from rank_bm25 import BM25Okapi

_lock = threading.Lock()
_index: BM25Okapi | None = None
_texts: list[str] = []
_ids: list[int] = []
_meta: list[dict] = []


def _tokenize(text: str) -> list[str]:
    return [t for t in text.lower().split() if t.strip()]


def rebuild(chunks: list[dict]) -> None:
    """chunks: [{'id', 'text', 'make', 'model', 'year', 'section'}]"""
    global _index, _texts, _ids, _meta
    with _lock:
        _texts = [c["text"] for c in chunks]
        _ids = [c["id"] for c in chunks]
        _meta = [
            {
                "make": c.get("make", ""),
                "model": c.get("model", ""),
                "year": c.get("year"),
                "section": c.get("section", ""),
                "document_id": c.get("document_id"),
            }
            for c in chunks
        ]
        _index = BM25Okapi([_tokenize(t) for t in _texts]) if _texts else None


def is_built() -> bool:
    return _index is not None


def search(query: str, k: int = 8) -> list[dict]:
    with _lock:
        if _index is None or not _texts:
            return []
        terms = _tokenize(query)
        scores = list(_index.get_scores(terms))
        if max(scores) <= 0:
            # Degenerate IDF: in a tiny corpus (e.g. a single document) every
            # term appears everywhere, so BM25Okapi idf is non-positive and
            # all scores collapse to <= 0. Fall back to raw term overlap.
            scores = [
                sum(_index.doc_freqs[i].get(t, 0) for t in terms)
                for i in range(len(_texts))
            ]
    ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    out = []
    max_score = max(scores) if len(scores) else 0
    for i in ranked[:k]:
        if scores[i] <= 0:
            continue
        out.append(
            {
                "id": _ids[i],
                "text": _texts[i],
                "metadata": dict(_meta[i]),
                "chunk_id": _ids[i],
                "score": float(scores[i]) / float(max_score or 1),
            }
        )
    return out


def filter_hits(
    hits: list[dict], make: str | None, model: str | None, year: int | None
) -> list[dict]:
    def ok(meta: dict) -> bool:
        if make and meta.get("make") and meta["make"] != make.lower():
            return False
        if model and meta.get("model") and meta["model"] != model.lower():
            return False
        if year and meta.get("year") and int(meta["year"]) != int(year):
            return False
        return True

    filtered = [h for h in hits if ok(h["metadata"])]
    return filtered if filtered else hits
