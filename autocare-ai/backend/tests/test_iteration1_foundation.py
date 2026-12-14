"""Iteration 1 tests — foundation, auth, RBAC, role layouts."""


def test_register_login_me(client):
    r = client.post(
        "/api/auth/register",
        json={"name": "Casey", "email": "casey@t.com", "password": "secret123"},
    )
    assert r.status_code == 201
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    me = client.get("/api/users/me", headers=h)
    assert me.status_code == 200
    assert me.json()["role"] == "customer"


def test_duplicate_register_conflict(client):
    payload = {"name": "A", "email": "dup@t.com", "password": "secret123"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/register", json=payload).status_code == 409


def test_login_invalid_credentials(client):
    client.post(
        "/api/auth/register",
        json={"name": "B", "email": "b@t.com", "password": "secret123"},
    )
    r = client.post("/api/auth/login", json={"email": "b@t.com", "password": "wrongpass"})
    assert r.status_code == 401


def test_unauthenticated_rejected(client):
    assert client.get("/api/users/me").status_code == 401


def test_role_specific_layouts(client, customer, advisor):
    cust = client.get("/api/layout/config", headers=customer).json()
    adv = client.get("/api/layout/config", headers=advisor).json()
    assert cust["area"] == "customer" and cust["is_staff"] is False
    assert adv["area"] == "staff" and adv["is_staff"] is True
    assert any(n["id"] == "dashboard" for n in adv["nav"])
    assert not any(n["id"] == "dashboard" for n in cust["nav"])
    assert "read:own" in cust["permissions"]
