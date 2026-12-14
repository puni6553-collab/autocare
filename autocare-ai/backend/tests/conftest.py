"""Pytest configuration: forces an isolated, offline test environment.

Environment variables are set BEFORE any app import so config picks them up
(load_dotenv does not override existing vars).
"""

from __future__ import annotations

import os
import uuid
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
TEST_DB = BACKEND_DIR / "test_autocare.db"

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["TESTING"] = "true"
os.environ["GEMINI_API_KEY"] = ""  # offline: hash embeddings, no LLM calls
os.environ["CHROMA_DIR"] = str(BACKEND_DIR / "data" / "test_chroma")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client():
    # clean slate: remove leftovers from previous runs BEFORE app/chroma init
    if TEST_DB.exists():
        TEST_DB.unlink()
    stale_chroma = BACKEND_DIR / "data" / "test_chroma"
    if stale_chroma.exists():
        import shutil

        shutil.rmtree(stale_chroma, ignore_errors=True)
    from app.main import app
    from app.database.session import init_db

    init_db()
    _seed_reference_data()
    with TestClient(app) as c:
        yield c
    try:
        from app.database.session import engine

        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink(missing_ok=True)
    except OSError:
        pass  # Windows may still hold the file; start-of-run cleanup handles it


def _seed_reference_data() -> None:
    """Minimal technicians, bays and parts so booking/inventory tests work."""
    from sqlmodel import Session, select

    from app.database.models import Part, ServiceBay, Technician
    from app.database.session import engine

    with Session(engine) as session:
        if session.exec(select(Technician)).first():
            return
        session.add_all(
            [
                Technician(name="Tech A", skills=["general", "brakes", "engine"], branch_id=1),
                Technician(name="Tech B", skills=["electrical", "hvac"], branch_id=1),
            ]
        )
        session.add_all(
            [
                ServiceBay(branch_id=1, bay_type="general"),
                ServiceBay(branch_id=1, bay_type="alignment"),
            ]
        )
        session.add_all(
            [
                Part(part_number="BRK-1001", name="Front Brake Pad Set",
                     compatible_models=["toyota corolla"], stock_qty=8, reorder_level=3),
                Part(part_number="OIL-5W30", name="Synthetic Oil 5W-30",
                     compatible_models=[], stock_qty=2, reorder_level=5),
                Part(part_number="BAT-55R", name="Battery 55R",
                     compatible_models=["honda civic"], stock_qty=0, reorder_level=2),
            ]
        )
        session.commit()


def _register(client: TestClient, role: str = "customer", email: str | None = None) -> dict:
    email = email or f"{role}-{uuid.uuid4().hex[:8]}@test.com"
    r = client.post(
        "/api/auth/register",
        json={"name": f"Test {role}", "email": email, "password": "secret123", "role": role},
    )
    assert r.status_code == 201, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def customer(client):
    return _register(client, "customer")


@pytest.fixture
def customer2(client):
    return _register(client, "customer")


@pytest.fixture
def advisor(client):
    return _register(client, "advisor")


@pytest.fixture
def inventory(client):
    return _register(client, "inventory")
