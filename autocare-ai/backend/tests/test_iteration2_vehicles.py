"""Iteration 2 tests — vehicles, ownership, guided intake, request status."""


def _vehicle(client, h, make="Toyota", model="Corolla"):
    r = client.post(
        "/api/vehicles",
        headers=h,
        json={"make": make, "model": model, "year": 2020, "registration_no": "T-1",
              "odometer": 10000},
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_vehicle_crud_and_ownership(client, customer, customer2, advisor):
    v = _vehicle(client, customer)
    listed = client.get("/api/vehicles", headers=customer).json()
    assert len(listed) == 1

    # another customer cannot read it
    assert client.get(f"/api/vehicles/{v['id']}", headers=customer2).status_code == 403
    # staff can
    assert client.get(f"/api/vehicles/{v['id']}", headers=advisor).status_code == 200

    patched = client.patch(
        f"/api/vehicles/{v['id']}", headers=customer,
        json={"make": "Toyota", "model": "Corolla", "year": 2021,
              "registration_no": "T-1", "odometer": 12000},
    )
    assert patched.status_code == 200 and patched.json()["odometer"] == 12000


def test_service_request_intake_and_status(client, customer, advisor):
    v = _vehicle(client, customer)
    r = client.post(
        "/api/service-requests",
        headers=customer,
        json={
            "vehicle_id": v["id"],
            "description": "Grinding noise when braking",
            "warning_lights": "None",
            "noises": "Grinding",
            "odours": "",
            "vibration": "Shudder when braking",
            "driving_conditions": "City",
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert "not a diagnosis" in body["summary"]
    assert body["status"] == "submitted"

    # customers cannot change status
    assert client.patch(
        f"/api/service-requests/{body['id']}/status",
        headers=customer, json={"status": "completed"},
    ).status_code == 403

    ok = client.patch(
        f"/api/service-requests/{body['id']}/status",
        headers=advisor, json={"status": "triaged"},
    )
    assert ok.status_code == 200 and ok.json()["status"] == "triaged"


def test_request_requires_own_vehicle(client, customer, customer2):
    v = _vehicle(client, customer)
    r = client.post(
        "/api/service-requests", headers=customer2,
        json={"vehicle_id": v["id"], "description": "hello"},
    )
    assert r.status_code == 404


def test_vehicle_history_endpoint(client, customer):
    v = _vehicle(client, customer)
    r = client.get(f"/api/vehicles/{v['id']}/history", headers=customer)
    assert r.status_code == 200 and r.json() == []
