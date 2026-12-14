"""One-off: rebuild the chroma vector index from the SQL chunk table."""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlmodel import Session, select

from app.ai.rag import store as vector_store
from app.core.config import settings
from app.database.models import Document, DocumentChunk
from app.database.session import engine


def main() -> None:
    if settings.CHROMA_DIR.exists():
        shutil.rmtree(settings.CHROMA_DIR, ignore_errors=True)
    with Session(engine) as session:
        docs = {d.id: d for d in session.exec(select(Document)).all()}
        chunks = session.exec(select(DocumentChunk)).all()
        ids, texts, metas = [], [], []
        for c in chunks:
            doc = docs.get(c.document_id)
            if doc is None:
                continue
            ids.append(f"doc{doc.id}-chunk{c.id}")
            texts.append(c.text)
            metas.append(
                {
                    "document_id": doc.id,
                    "title": doc.title,
                    "section": c.section,
                    "make": c.make or "",
                    "model": c.model or "",
                    "year": c.year if c.year else 0,
                    "chunk_id": c.id,
                }
            )
        vector_store.add_chunks(ids=ids, documents=texts, metadatas=metas)
        print(f"rebuilt index: {len(ids)} chunks from {len(docs)} documents")


if __name__ == "__main__":
    main()
