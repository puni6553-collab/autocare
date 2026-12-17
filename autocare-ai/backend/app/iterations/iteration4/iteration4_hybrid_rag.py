"""Iteration 4 — Advanced Hybrid RAG.

BM25 keyword retrieval + vector retrieval, reciprocal-rank fusion (RRF),
vehicle metadata filters, optional LLM reranking, and abstention when the
fused evidence is insufficient.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

if __package__ in (None, ""):  # direct run: python iteration4_hybrid_rag.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.ai.llm import generate, llm_available
from app.ai.rag import bm25_index
from app.iterations.iteration3.iteration3_rag import (
    ABSTAIN_MESSAGE,
    _citation,
    format_answer,
    retrieve,
)
from app.core.config import settings
from app.core.security import get_current_user
from app.database.models import DocumentChunk, User
from app.database.session import get_session
from app.schemas import HybridQueryIn, QueryOut

router = APIRouter(prefix="/api", tags=["iteration4-hybrid-rag"])


def _ensure_index(session: Session) -> None:
    rows = session.exec(select(DocumentChunk)).all()
    if not bm25_index.is_built() or len(rows) != len(bm25_index._texts):
        bm25_index.rebuild(
            [
                {
                    "id": c.id,
                    "text": c.text,
                    "make": c.make,
                    "model": c.model,
                    "year": c.year,
                    "section": c.section,
                    "document_id": c.document_id,
                }
                for c in rows
            ]
        )


def _fusion_key(item: dict) -> str:
    """Vector ids (docN-chunkM) and BM25 ids (chunk row id) must map together."""
    meta = item.get("metadata") or {}
    chunk_id = meta.get("chunk_id") or item.get("chunk_id")
    if chunk_id is not None:
        return f"chunk:{chunk_id}"
    return f"id:{item.get('id')}"


def rrf_fuse(rankings: list[list[dict]], k: int = settings.RRF_K) -> list[dict]:
    """Reciprocal Rank Fusion over multiple ranked result lists."""
    fused: dict[str, dict] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            key = _fusion_key(item)
            score = 1.0 / (k + rank)
            if key in fused:
                fused[key]["fused_score"] += score
                fused[key]["rank_hits"] += 1
            else:
                fused[key] = {**item, "fused_score": score, "rank_hits": 1}
    ordered = sorted(fused.values(), key=lambda x: x["fused_score"], reverse=True)
    return ordered


def rerank(question: str, hits: list[dict]) -> list[dict]:
    """Optional LLM rerank: ask the model to order chunk ids by relevance."""
    if not llm_available() or len(hits) <= 1:
        return hits
    listing = "\n".join(
        f"- id={h['id']}: {h['text'][:400]}" for h in hits
    )
    prompt = (
        "Rank the following passages by relevance to the question. Return JSON: "
        '{"order": ["<id>", ...]} listing only the ids, most relevant first.\n\n'
        f"QUESTION: {question}\n\nPASSAGES:\n{listing}"
    )
    try:
        from app.ai.llm import generate_json

        data = generate_json(prompt, system="You are a precise relevance ranker.")
        order = data.get("order", [])
        by_id = {str(h["id"]): h for h in hits}
        ranked = [by_id[i] for i in order if i in by_id]
        remaining = [h for h in hits if str(h["id"]) not in set(order)]
        return ranked + remaining
    except Exception:
        return hits


@router.post("/assistant/hybrid-query", response_model=QueryOut)
def hybrid_query(
    payload: HybridQueryIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    _ensure_index(session)
    k = payload.top_k or settings.HYBRID_TOP_K

    vector_hits = retrieve(payload.question, k, payload.make, payload.model, payload.year)
    bm25_hits = bm25_index.search(payload.question, k=k)
    bm25_hits = bm25_index.filter_hits(bm25_hits, payload.make, payload.model, payload.year)

    fused = rrf_fuse([vector_hits, bm25_hits])
    if payload.use_rerank:
        fused = rerank(payload.question, fused)

    top = fused[:k]
    if not top:
        return QueryOut(answer=ABSTAIN_MESSAGE, citations=[], retrieved=0,
                        abstained=True, mode="hybrid")

    best = top[0].get("fused_score", 0)
    rank_hits = top[0].get("rank_hits", 1)
    # Abstain when evidence is weak: single-source, low-support top result.
    weak = best < 0.02 and rank_hits < 2
    if weak:
        return QueryOut(answer=ABSTAIN_MESSAGE,
                        citations=[_citation(i, h) for i, h in enumerate(top[:3], 1)],
                        retrieved=len(top), abstained=True, mode="hybrid")

    if not llm_available():
        snippets = "\n".join(f"- {h['text'][:200]}" for h in top[:3])
        return QueryOut(
            answer=f"Hybrid retrieval (LLM offline):\n{snippets}",
            citations=[_citation(i, h) for i, h in enumerate(top, 1)],
            retrieved=len(top), abstained=False, mode="hybrid",
        )

    answer, citations = format_answer(payload.question, top)
    return QueryOut(answer=answer, citations=citations, retrieved=len(top),
                    abstained=False, mode="hybrid")


if __name__ == "__main__":
    print(f"iteration4 router OK — {len(router.routes)} routes")
