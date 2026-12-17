"""Iteration 3 — Basic RAG.

Document upload → parse → chunk → Gemini embeddings → ChromaDB → semantic
retrieval → cited answers with abstention when evidence is insufficient.
"""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlmodel import Session, select

if __package__ in (None, ""):  # direct run: python iteration3_rag.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.ai.llm import generate, llm_available
from app.ai.rag.chunker import chunk_text, extract_text
from app.ai.rag import store as vector_store
from app.core.config import settings
from app.core.permissions import is_staff
from app.core.security import get_current_user
from app.database.models import Document, DocumentChunk, User
from app.database.session import get_session
from app.schemas import Citation, DocumentOut, QueryIn, QueryOut

router = APIRouter(prefix="/api", tags=["iteration3-rag"])

ALLOWED_EXT = {".txt", ".md", ".pdf"}


@router.post("/documents", response_model=DocumentOut, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(""),
    make: str = Form(""),
    model: str = Form(""),
    year: int | None = Form(None),
    document_type: str = Form("manual"),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if not is_staff(user.role):
        raise HTTPException(status_code=403, detail="Staff only: document ingestion")
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXT:
        raise HTTPException(status_code=422, detail=f"Unsupported file type: {suffix}")

    storage_name = f"{uuid.uuid4().hex}{suffix}"
    path = settings.UPLOADS_DIR / storage_name
    content = await file.read()
    path.write_bytes(content)

    text = extract_text(path)
    if not text.strip():
        raise HTTPException(status_code=422, detail="No extractable text in document")

    document = Document(
        title=title or Path(file.filename or "untitled").stem,
        make=make.lower(),
        model=model.lower(),
        year=year,
        document_type=document_type,
        storage_path=str(path),
    )
    session.add(document)
    session.commit()
    session.refresh(document)

    chunks = chunk_text(text)
    ids, texts, metas = [], [], []
    for c in chunks:
        chunk = DocumentChunk(
            document_id=document.id,
            text=c["text"],
            make=document.make,
            model=document.model,
            year=document.year,
            section=c["section"],
            chunk_index=c["index"],
        )
        session.add(chunk)
        session.commit()
        session.refresh(chunk)
        ids.append(f"doc{document.id}-chunk{chunk.id}")
        texts.append(c["text"])
        metas.append(
            {
                "document_id": document.id,
                "title": document.title,
                "section": c["section"],
                "make": document.make,
                "model": document.model,
                "year": document.year if document.year else 0,
                "chunk_id": chunk.id,
            }
        )
    if ids:
        vector_store.add_chunks(ids=ids, documents=texts, metadatas=metas)
        from app.ai.rag import bm25_index

        bm25_index.rebuild(_load_chunks(session))

    document.chunk_count = len(chunks)
    session.add(document)
    session.commit()
    session.refresh(document)
    return document


def _load_chunks(session: Session) -> list[dict]:
    rows = session.exec(select(DocumentChunk)).all()
    return [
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


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return session.exec(select(Document).order_by(Document.created_at.desc())).all()


def retrieve(query: str, k: int, make: str | None, model: str | None, year: int | None) -> list[dict]:
    where = vector_store.build_where(make, model, year)
    return vector_store.search(query, k=k, where=where)


def format_answer(question: str, hits: list[dict]) -> tuple[str, list[Citation]]:
    citations: list[Citation] = []
    evidence_lines = []
    for i, hit in enumerate(hits, start=1):
        meta = hit["metadata"]
        citations.append(
            Citation(
                index=i,
                document_id=int(meta.get("document_id", 0)),
                title=meta.get("title", "Document"),
                section=meta.get("section", ""),
                snippet=hit["text"][:300],
            )
        )
        evidence_lines.append(f"[{i}] ({meta.get('title', 'Document')} — {meta.get('section', 'General')})\n{hit['text']}")

    prompt = (
        "You are an assistant for an automotive service centre. Answer ONLY using the "
        "evidence below. Cite sources inline using [1], [2] style markers. If the evidence "
        "is insufficient, say you cannot answer from the approved documents. Never invent "
        "repair steps, torque values, fluid specifications, or maintenance intervals.\n\n"
        f"EVIDENCE:\n\n" + "\n\n".join(evidence_lines) + f"\n\nQUESTION: {question}"
    )
    answer = generate(prompt, system="You are a careful automotive documentation assistant.")
    return answer, citations


ABSTAIN_MESSAGE = (
    "I don't have enough evidence in the approved documents to answer that. "
    "Please rephrase, or contact a service advisor."
)


@router.post("/assistant/query", response_model=QueryOut)
def assistant_query(
    payload: QueryIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    k = payload.top_k or settings.TOP_K
    hits = retrieve(payload.question, k, payload.make, payload.model, payload.year)
    relevant = [h for h in hits if h["score"] >= settings.MIN_RELEVANCE_SCORE]
    if not relevant:
        return QueryOut(answer=ABSTAIN_MESSAGE, citations=[], retrieved=len(hits),
                        abstained=True, mode="vector")
    if not llm_available():
        snippets = "\n".join(f"- {h['text'][:200]}" for h in relevant[:3])
        return QueryOut(
            answer=f"Retrieved evidence (LLM offline):\n{snippets}",
            citations=[_citation(i, h) for i, h in enumerate(relevant, 1)],
            retrieved=len(hits), abstained=False, mode="vector",
        )
    answer, citations = format_answer(payload.question, relevant)
    return QueryOut(answer=answer, citations=citations, retrieved=len(hits),
                    abstained=False, mode="vector")


def _citation(index: int, hit: dict) -> Citation:
    meta = hit["metadata"]
    return Citation(
        index=index,
        document_id=int(meta.get("document_id", 0)),
        title=meta.get("title", "Document"),
        section=meta.get("section", ""),
        snippet=hit["text"][:300],
    )


if __name__ == "__main__":
    print(f"iteration3 router OK — {len(router.routes)} routes")
