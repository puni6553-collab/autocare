"""Iteration 6 tests — LangGraph workflow: escalation path + full proposal."""


def test_escalation_path_for_brake_failure(client, advisor):
    r = client.post(
        "/api/assistant/proposal", headers=advisor,
        json={"concern": "I lost my brakes and have brake failure", "make": "Toyota",
              "model": "Corolla", "year": 2020},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["escalation_required"] is True
    assert body["proposal"]["type"] == "escalation"
    assert "brake_failure" in body["safety"]["matched_rules"]
    assert body["proposal"]["agents_run"] == ["safety"]


def test_full_proposal_for_routine_concern(client, advisor):
    r = client.post(
        "/api/assistant/proposal", headers=advisor,
        json={"concern": "Routine check before a road trip, no problems noticed",
              "make": "Toyota", "model": "Corolla", "year": 2020},
    )
    assert r.status_code == 200, r.text
    proposal = r.json()["proposal"]
    assert proposal["type"] == "service_proposal"
    assert len(proposal["checklist"]) >= 1
    assert "proposed_slots" in proposal
    assert "safety" in proposal["agents_run"]
    assert "coordinator" in proposal["agents_run"]
    assert "not a diagnosis" in proposal["disclaimer"].lower()


def test_agents_listing(client, advisor):
    agents = client.get("/api/assistant/agents", headers=advisor).json()
    names = {a["name"] for a in agents}
    assert {"coordinator", "intake", "documentation", "maintenance", "parts",
            "scheduling", "safety"} == names


def test_proposal_requires_concern(client, advisor):
    r = client.post("/api/assistant/proposal", headers=advisor, json={})
    assert r.status_code == 422
