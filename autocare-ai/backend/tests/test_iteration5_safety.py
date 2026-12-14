"""Iteration 5 tests — deterministic red-flag rules, escalation, audit."""


def _request(client, h, vehicle_id, description, **extra):
    payload = {"vehicle_id": vehicle_id, "description": description, **extra}
    r = client.post("/api/service-requests", headers=h, json=payload)
    assert r.status_code == 201, r.text
    return r.json()


def _vehicle(client, h):
    r = client.post(
        "/api/vehicles", headers=h,
        json={"make": "Toyota", "model": "Corolla", "year": 2020},
    )
    return r.json()


def test_red_flag_escalates(client, customer, advisor):
    v = _vehicle(client, customer)
    req = _request(client, customer, v["id"], "I have brake failure, the brakes stopped working")
    r = client.post(f"/api/service-requests/{req['id']}/assess", headers=advisor)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["severity"] == "critical"
    assert "brake_failure" in body["matched_rules"]
    assert body["escalation_status"] == "open"
    assert "towing" in body["customer_message"].lower()

    escalations = client.get("/api/safety/escalations", headers=advisor).json()
    assert any(e["assessment"]["request_id"] == req["id"] for e in escalations)


def test_no_red_flag_is_none(client, customer, advisor):
    v = _vehicle(client, customer)
    req = _request(client, customer, v["id"], "Routine oil change please")
    body = client.post(f"/api/service-requests/{req['id']}/assess", headers=advisor).json()
    assert body["severity"] == "none"
    assert body["escalation_status"] == "none"
    assert body["matched_rules"] == []


def test_escalations_staff_only(client, customer, advisor):
    assert client.get("/api/safety/escalations", headers=customer).status_code == 403
    assert client.get("/api/safety/escalations", headers=advisor).status_code == 200


def test_customer_can_assess_own_request(client, customer):
    v = _vehicle(client, customer)
    req = _request(client, customer, v["id"], "Strong smell of fuel after driving")
    r = client.post(f"/api/service-requests/{req['id']}/assess", headers=customer)
    assert r.status_code == 200
    assert r.json()["severity"] == "high"


def test_resolve_escalation(client, customer, advisor):
    v = _vehicle(client, customer)
    req = _request(client, customer, v["id"], "smoke coming from the engine bay")
    assessment = client.post(
        f"/api/service-requests/{req['id']}/assess", headers=advisor
    ).json()
    r = client.post(
        f"/api/safety/escalations/{assessment['id']}/resolve",
        headers=advisor,
        json={"resolution": "resolved", "customer_message": "Tow arranged."},
    )
    assert r.status_code == 200
    assert r.json()["escalation_status"] == "resolved"


def test_rules_endpoint(client, advisor):
    rules = client.get("/api/safety/rules", headers=advisor).json()
    ids = {r["id"] for r in rules}
    assert {"brake_failure", "steering_loss", "smoke_fire", "fuel_smell",
            "severe_overheat"} <= ids
