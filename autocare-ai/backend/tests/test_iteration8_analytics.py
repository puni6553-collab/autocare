"""Iteration 8 tests — dashboard, metrics, narrative, evaluation runner."""


def test_dashboard_staff_only(client, customer, advisor):
    assert client.get("/api/dashboard/summary", headers=customer).status_code == 403
    r = client.get("/api/dashboard/summary", headers=advisor)
    assert r.status_code == 200
    body = r.json()
    for key in ("service_requests", "appointments", "open_escalations",
                "low_stock_parts", "audit_events"):
        assert key in body


def test_metrics_structure(client, advisor):
    r = client.get("/api/dashboard/metrics", headers=advisor)
    assert r.status_code == 200
    body = r.json()
    assert "appointments_by_status" in body
    assert "technician_workload" in body
    assert "requests_by_category" in body
    assert "stock_alerts" in body


def test_narrative_deterministic_offline(client, advisor):
    r = client.post("/api/dashboard/narrative", headers=advisor)
    assert r.status_code == 200
    body = r.json()
    assert body["source"] in ("llm", "deterministic")
    assert len(body["narrative"]) > 40


def test_evaluation_run(client, advisor, customer):
    assert client.post("/api/evaluations/run?kind=rag", headers=customer).status_code == 403
    r = client.post("/api/evaluations/run?kind=rag", headers=advisor)
    assert r.status_code == 200, r.text
    run = r.json()
    assert run["kind"] == "rag"
    assert 0.0 <= run["score"] <= 1.0
    assert any(item["kind"] == "rag" for item in run["results"])

    bad = client.post("/api/evaluations/run?kind=nope", headers=advisor)
    assert bad.status_code == 422

    listed = client.get("/api/evaluations", headers=advisor).json()
    assert len(listed) >= 1
