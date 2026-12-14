"""Iteration 3 tests — document ingestion, retrieval, citations, abstention."""

SAMPLE = """# Tyre Pressure Guide

The recommended tyre pressure is 2.2 bar (32 psi) for front tyres.
Check pressure when tyres are cold.

## Engine Oil

Change engine oil every 10,000 km or once a year with 0W-20 synthetic oil.
"""


def _upload(client, h, filename="manual.txt", content=SAMPLE, make="toyota"):
    return client.post(
        "/api/documents",
        headers=h,
        files={"file": (filename, content.encode(), "text/plain")},
        data={"title": "Test Manual", "make": make, "model": "corolla",
              "year": "2020", "document_type": "manual"},
    )


def test_upload_and_list(client, advisor):
    r = _upload(client, advisor)
    assert r.status_code == 201, r.text
    assert r.json()["chunk_count"] >= 1
    listed = client.get("/api/documents", headers=advisor).json()
    assert len(listed) >= 1


def test_upload_requires_staff(client, customer):
    assert _upload(client, customer).status_code == 403


def test_relevant_query_returns_citations(client, advisor):
    _upload(client, advisor)
    r = client.post(
        "/api/assistant/query", headers=advisor,
        json={"question": "What is the recommended tyre pressure?", "make": "toyota"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["abstained"] is False
    assert len(body["citations"]) >= 1
    assert "psi" in body["answer"].lower() or "bar" in body["answer"].lower()


def test_irrelevant_query_abstains(client, advisor):
    r = client.post(
        "/api/assistant/query", headers=advisor,
        json={"question": "zzqx blorf wumble quantifoil"},
    )
    assert r.status_code == 200
    assert r.json()["abstained"] is True
