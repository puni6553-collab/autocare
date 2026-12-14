"""Iteration 7 tests — availability, confirmation, double-booking, inventory."""

from datetime import datetime, timedelta, timezone


def _weekday_at(hour=11):
    day = datetime.now(timezone.utc).date() + timedelta(days=1)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return datetime(day.year, day.month, day.day, hour, 0, tzinfo=timezone.utc)


def _vehicle(client, h):
    r = client.post("/api/vehicles", headers=h,
                    json={"make": "Toyota", "model": "Corolla", "year": 2020})
    return r.json()


def test_availability_lists_slots(client, advisor):
    day = _weekday_at().date().isoformat()
    r = client.get(f"/api/appointments/availability?date={day}", headers=advisor)
    assert r.status_code == 200
    assert len(r.json()["slots"]) >= 1


def test_proposal_confirm_and_double_booking(client, customer, advisor):
    v = _vehicle(client, customer)
    start = _weekday_at(11)
    r = client.post(
        "/api/appointments/proposals", headers=customer,
        json={"vehicle_id": v["id"], "branch_id": 1, "service_type": "general",
              "starts_at": start.isoformat(), "duration_minutes": 60},
    )
    assert r.status_code == 201, r.text
    appt = r.json()
    assert appt["status"] == "proposed"

    ok = client.post(f"/api/appointments/{appt['id']}/confirm", headers=customer)
    assert ok.status_code == 200 and ok.json()["status"] == "confirmed"

    # double confirm rejected
    assert client.post(
        f"/api/appointments/{appt['id']}/confirm", headers=customer
    ).status_code == 409

    # same slot again → conflict
    r2 = client.post(
        "/api/appointments/proposals", headers=customer,
        json={"vehicle_id": v["id"], "branch_id": 1, "service_type": "general",
              "starts_at": start.isoformat(), "duration_minutes": 60},
    )
    assert r2.status_code == 409


def test_reschedule_and_cancel(client, customer):
    v = _vehicle(client, customer)
    start = _weekday_at(14)
    appt = client.post(
        "/api/appointments/proposals", headers=customer,
        json={"vehicle_id": v["id"], "starts_at": start.isoformat()},
    ).json()
    new_start = _weekday_at(15)
    if new_start == start:
        new_start = _weekday_at(16)
    r = client.post(
        f"/api/appointments/{appt['id']}/reschedule", headers=customer,
        json={"starts_at": new_start.isoformat(), "branch_id": 1},
    )
    assert r.status_code == 200
    assert r.json()["starts_at"].startswith(new_start.date().isoformat())

    cancelled = client.post(f"/api/appointments/{appt['id']}/cancel", headers=customer)
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "cancelled"


def test_inventory_permissions_and_low_stock(client, customer, inventory):
    parts = client.get("/api/parts", headers=customer).json()
    assert len(parts) >= 1
    low = client.get("/api/parts/low-stock", headers=customer).json()
    assert all(p["stock_qty"] <= p["reorder_level"] for p in low)

    # customers cannot adjust stock
    assert client.post(
        f"/api/parts/{parts[0]['id']}/adjust", headers=customer,
        json={"delta": -1, "reason": "x"},
    ).status_code == 403

    ok = client.post(
        f"/api/parts/{parts[0]['id']}/adjust", headers=inventory,
        json={"delta": 5, "reason": "restock"},
    )
    assert ok.status_code == 200
    assert ok.json()["stock_qty"] == parts[0]["stock_qty"] + 5

    # negative stock rejected
    assert client.post(
        f"/api/parts/{parts[0]['id']}/adjust", headers=inventory,
        json={"delta": -9999, "reason": "oops"},
    ).status_code == 409
