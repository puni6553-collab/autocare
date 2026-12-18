"""Iteration 2 tests — vehicles, ownership, guided intake, request status, ratings."""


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


def _request(client, customer, description="Grinding noise when braking"):
    v = _vehicle(client, customer)
    r = client.post(
        "/api/service-requests", headers=customer,
        json={"vehicle_id": v["id"], "description": description},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_rating_flow(client, customer, customer2, advisor):
    req_id = _request(client, customer)

    # not completed yet
    early = client.post(
        f"/api/service-requests/{req_id}/rating", headers=customer,
        json={"rating": 5, "comment": "too early"},
    )
    assert early.status_code == 409

    done = client.patch(
        f"/api/service-requests/{req_id}/status", headers=advisor,
        json={"status": "completed"},
    )
    assert done.status_code == 200

    # staff cannot rate
    assert (
        client.post(
            f"/api/service-requests/{req_id}/rating", headers=advisor,
            json={"rating": 5},
        ).status_code
        == 403
    )
    # someone else's request
    assert (
        client.post(
            f"/api/service-requests/{req_id}/rating", headers=customer2,
            json={"rating": 1},
        ).status_code
        == 403
    )
    # out of range values
    assert (
        client.post(
            f"/api/service-requests/{req_id}/rating", headers=customer,
            json={"rating": 0},
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/api/service-requests/{req_id}/rating", headers=customer,
            json={"rating": 6},
        ).status_code
        == 422
    )

    created = client.post(
        f"/api/service-requests/{req_id}/rating", headers=customer,
        json={"rating": 4, "comment": "  Job done quickly.  "},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["rating"] == 4
    assert body["request_id"] == req_id
    assert body["comment"] == "Job done quickly."

    # one rating per request
    assert (
        client.post(
            f"/api/service-requests/{req_id}/rating", headers=customer,
            json={"rating": 1},
        ).status_code
        == 409
    )

    read = client.get(f"/api/service-requests/{req_id}/rating", headers=customer)
    assert read.status_code == 200 and read.json()["rating"] == 4
    assert (
        client.get(
            f"/api/service-requests/{req_id}/rating", headers=customer2
        ).status_code
        == 403
    )
    # unrated request has no rating
    other = _request(client, customer, "Second concern")
    assert (
        client.get(f"/api/service-requests/{other}/rating", headers=customer).status_code
        == 404
    )


def test_ratings_listing_and_dashboard(client, customer, customer2, advisor):
    req_id = _request(client, customer, "Tyre replacement")
    client.patch(
        f"/api/service-requests/{req_id}/status", headers=advisor,
        json={"status": "completed"},
    )
    client.post(
        f"/api/service-requests/{req_id}/rating", headers=customer,
        json={"rating": 3, "comment": "Fine, but slow."},
    )

    mine = client.get("/api/ratings", headers=customer)
    assert mine.status_code == 200 and len(mine.json()) == 1
    assert mine.json()[0]["request_id"] == req_id
    assert client.get("/api/ratings", headers=customer2).json() == []

    everyone = client.get("/api/ratings", headers=advisor).json()
    assert len(everyone) >= 1
    assert any(r["request_id"] == req_id for r in everyone)

    summary = client.get("/api/dashboard/summary", headers=advisor)
    assert summary.status_code == 200
    assert summary.json()["ratings"] == len(everyone)
    expected_avg = round(sum(r["rating"] for r in everyone) / len(everyone), 2)
    assert summary.json()["avg_rating"] == expected_avg

    recent = client.get("/api/dashboard/metrics", headers=advisor).json()["recent_ratings"]
    assert any(
        r["request_id"] == req_id and r["rating"] == 3 for r in recent
    )
