"""Text extraction and chunking for RAG ingestion (Iteration 3)."""

from __future__ import annotations

import re
from pathlib import Path

if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.core.config import settings


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        return "\n\n".join((page.extract_text() or "") for page in reader.pages)
    return path.read_text(encoding="utf-8", errors="ignore")


def _split_sections(text: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_title, current_lines = "General", []
    heading = re.compile(r"^(#{1,4}\s+.+|[A-Z][A-Z0-9 \-/&]{5,})$")
    for line in text.splitlines():
        if heading.match(line.strip()) and current_lines:
            sections.append((current_title, "\n".join(current_lines).strip()))
            current_title = re.sub(r"^#+\s*", "", line.strip())
            current_lines = []
        else:
            current_lines.append(line)
    if current_lines:
        sections.append((current_title, "\n".join(current_lines).strip()))
    return [(t, b) for t, b in sections if b]


def chunk_text(text: str) -> list[dict]:
    size, overlap = settings.CHUNK_SIZE, settings.CHUNK_OVERLAP
    chunks: list[dict] = []
    for section, body in _split_sections(text):
        words = body.split()
        if not words:
            continue
        start = 0
        index = 0
        while start < len(words):
            window = words[start : start + size]
            chunks.append(
                {"text": section + "\n" + " ".join(window), "section": section, "index": index}
            )
            index += 1
            if start + size >= len(words):
                break
            start += size - overlap
    return chunks


if __name__ == "__main__":
    samples = sorted((Path(__file__).resolve().parents[3] / "data" / "sample_documents").glob("*.txt"))
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else (samples[0] if samples else None)
    if target is None:
        print("no input file — pass a path: python chunker.py <file>")
    else:
        chunks = chunk_text(extract_text(target))
        print(f"{target.name}: {len(chunks)} chunks (size={settings.CHUNK_SIZE}, overlap={settings.CHUNK_OVERLAP})")
        for chunk in chunks[:5]:
            print(f"  [{chunk['section']}] {chunk['text'][:70].replace(chr(10), ' ')}...")
