"""Gemini LLM + embedding client with an offline hash-embedding fallback for tests."""

from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache

if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.core.config import settings

EMBED_DIM = 256


def llm_available() -> bool:
    return bool(settings.GEMINI_API_KEY)


@lru_cache(maxsize=1)
def _client():
    from google import genai

    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not set")
    return genai.Client(api_key=settings.GEMINI_API_KEY)


def generate(prompt: str, system: str | None = None, temperature: float = 0.2) -> str:
    if not llm_available():
        raise RuntimeError("LLM unavailable: GEMINI_API_KEY not set")
    contents = prompt
    config = {"temperature": temperature}
    if system:
        config["system_instruction"] = system
    response = _client().models.generate_content(
        model=settings.LLM_MODEL, contents=contents, config=config
    )
    return (response.text or "").strip()


def generate_json(prompt: str, system: str | None = None) -> dict:
    raw = generate(
        prompt + "\n\nRespond with a single valid JSON object only. No markdown fences.",
        system=system,
    )
    return _extract_json(raw)


def _extract_json(raw: str) -> dict:
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                pass
    return {}


def _hash_embedding(text: str) -> list[float]:
    vec = [0.0] * EMBED_DIM
    for token in re.findall(r"[a-z0-9]+", text.lower()):
        digest = hashlib.md5(token.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "little") % EMBED_DIM
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vec[idx] += sign
    norm = sum(v * v for v in vec) ** 0.5 or 1.0
    return [v / norm for v in vec]


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    if not llm_available():
        return [_hash_embedding(t) for t in texts]
    from google import genai

    response = _client().models.embed_content(model=settings.EMBEDDING_MODEL, contents=texts)
    vectors: list[list[float]] = []
    for item in response.embeddings:
        values = list(item.values)
        norm = sum(v * v for v in values) ** 0.5 or 1.0
        vectors.append([v / norm for v in values])
    return vectors


def embed_text(text: str) -> list[float]:
    return embed_texts([text])[0]


if __name__ == "__main__":
    print(f"llm_available={llm_available()} model={settings.LLM_MODEL}")
    if llm_available():
        print("chat:", generate("Reply with exactly: OK"))
    vector = embed_text("brake pad wear measurement")
    print(f"embedding dim={len(vector)}")
