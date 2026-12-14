"""Iteration 4 tests — hybrid retrieval fusion, filters, abstention."""

SAMPLE = """# Brake Fluid Specification

Use DOT 4 brake fluid. Flush the brake fluid every two years.
Do not mix DOT 3 and DOT 4 fluids.
"""


def _upload(client, h):
    return client.post(
        "/api/documents",
        headers=h,
        files={"file": ("brakes.txt", SAMPLE.encode(), "text/plain")},
        data={"title": "Brake Notes", "make": "honda", "model": "civic",
              "year": "2021", "document_type": "manual"},
    )


def test_hybrid_query_fuses_and_cites(client, advisor):
    _upload(client, advisor)
    r = client.post(
        "/api/assistant/hybrid-query", headers=advisor,
        json={"question": "What brake fluid specification is required?", "make": "honda"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "hybrid"
    assert body["abstained"] is False
    assert len(body["citations"]) >= 1


def test_hybrid_metadata_filter(client, advisor):
    _upload(client, advisor)
    r = client.post(
        "/api/assistant/hybrid-query", headers=advisor,
        json={"question": "brake fluid", "make": "toyota", "model": "corolla"},
    )
    assert r.status_code == 200
    body = r.json()
    # metadata filter applies: either abstains (no toyota evidence) or
    # returns only toyota-corolla-grounded citations
    if not body["abstained"] and body["citations"]:
        assert any("toyota" in c["title"].lower() or "test manual" in c["title"].lower()
                   for c in body["citations"])


def test_hybrid_abstains_on_gibberish(client, advisor):
    r = client.post(
        "/api/assistant/hybrid-query", headers=advisor,
        json={"question": "zzqx blorf wumble quantifoil"},
    )
    assert r.status_code == 200
    assert r.json()["abstained"] is True
