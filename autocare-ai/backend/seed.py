"""Seed synthetic demo data (doc 08: Live Demo Plan).

Usage: python seed.py
All records are synthetic. Passwords: the value set here for every seeded
user is Password123!
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlmodel import Session, select

from app.core.config import settings
from app.core.security import hash_password
from app.database.models import (
    Appointment,
    Branch,
    Customer,
    Part,
    ServiceBay,
    ServiceRating,
    ServiceRecord,
    ServiceRequest,
    Technician,
    User,
    Vehicle,
)
from app.database.session import engine, init_db

PASSWORD = "Password123!"
DOCS_DIR = Path(__file__).resolve().parent / "data" / "sample_documents"


def seed() -> None:
    init_db()
    with Session(engine) as session:
        if session.exec(select(User).where(User.email == "customer@demo.com")).first():
            print("Seed data already present — skipping.")
            return

        branches = [
            Branch(name="Downtown Service Centre", address="12 Main St"),
            Branch(name="Northside Workshop", address="88 Ring Rd"),
        ]
        session.add_all(branches)
        session.commit()
        for b in branches:
            session.refresh(b)

        users = {
            "customer": User(name="Casey Customer", email="customer@demo.com",
                             password_hash=hash_password(PASSWORD), role="customer"),
            "advisor": User(name="Avery Advisor", email="advisor@demo.com",
                            password_hash=hash_password(PASSWORD), role="advisor"),
            "technician": User(name="Terry Technician", email="tech@demo.com",
                               password_hash=hash_password(PASSWORD), role="technician"),
            "inventory": User(name="Sam Stock", email="inventory@demo.com",
                              password_hash=hash_password(PASSWORD), role="inventory"),
            "admin": User(name="Admin User", email="admin@demo.com",
                          password_hash=hash_password(PASSWORD), role="admin"),
        }
        session.add_all(users.values())
        session.commit()
        for u in users.values():
            session.refresh(u)

        customer = Customer(user_id=users["customer"].id, phone="+1-555-0100",
                            address="42 Synthetic Lane")
        session.add(customer)
        session.commit()
        session.refresh(customer)

        vehicles = [
            Vehicle(customer_id=customer.id, make="Toyota", model="Corolla", year=2019,
                    registration_no="SYN-0001", odometer=64000),
            Vehicle(customer_id=customer.id, make="Honda", model="Civic", year=2021,
                    registration_no="SYN-0002", odometer=31000),
        ]
        session.add_all(vehicles)
        session.commit()
        for v in vehicles:
            session.refresh(v)

        requests = [
            ServiceRequest(
                vehicle_id=vehicles[0].id, customer_id=customer.id,
                description="Grinding noise when braking and the pedal feels soft.",
                warning_lights="None", noises="Grinding from front wheels",
                odours="", vibration="Slight shudder when braking",
                driving_conditions="City traffic, short trips",
                summary="Concern: grinding noise when braking, soft pedal (informational only).",
                status="submitted", category="brakes",
            ),
            ServiceRequest(
                vehicle_id=vehicles[1].id, customer_id=customer.id,
                description="Routine check before a long road trip, no problems noticed.",
                summary="Concern: routine pre-trip check (informational only).",
                status="submitted", category="other",
            ),
            ServiceRequest(
                vehicle_id=vehicles[0].id, customer_id=customer.id,
                description="Strong smell of fuel when the car is parked after driving.",
                odours="Strong fuel smell",
                summary="Concern: fuel smell after driving (informational only).",
                status="submitted", category="engine",
            ),
        ]
        session.add_all(requests)
        session.commit()

        completed = [
            ServiceRequest(
                vehicle_id=vehicles[0].id, customer_id=customer.id,
                description="Front brake pads replaced after grinding noise.",
                noises="Grinding from front wheels",
                summary="Concern: front brake pad replacement (informational only).",
                status="completed", category="brakes",
            ),
            ServiceRequest(
                vehicle_id=vehicles[1].id, customer_id=customer.id,
                description="Scheduled oil and filter change before a long road trip.",
                summary="Concern: routine oil and filter change (informational only).",
                status="completed", category="engine",
            ),
        ]
        session.add_all(completed)
        session.commit()
        for r in completed:
            session.refresh(r)

        session.add_all(
            [
                ServiceRating(
                    request_id=completed[0].id, customer_id=customer.id, rating=5,
                    comment="Brakes feel brand new and the advisor explained everything.",
                ),
                ServiceRating(
                    request_id=completed[1].id, customer_id=customer.id, rating=4,
                    comment="Finished on time. Waiting area could be more comfortable.",
                ),
            ]
        )
        session.commit()

        technicians = [
            Technician(name="Terry Technician", skills=["general", "brakes", "engine"],
                       branch_id=branches[0].id),
            Technician(name="Niki Needy", skills=["electrical", "hvac"],
                       branch_id=branches[0].id),
            Technician(name="Morgan Motor", skills=["general", "tyres"],
                       branch_id=branches[1].id),
        ]
        session.add_all(technicians)
        bays = [
            ServiceBay(branch_id=branches[0].id, bay_type="general"),
            ServiceBay(branch_id=branches[0].id, bay_type="alignment"),
            ServiceBay(branch_id=branches[1].id, bay_type="general"),
        ]
        session.add_all(bays)
        session.commit()
        for t in technicians:
            session.refresh(t)
        for b in bays:
            session.refresh(b)

        parts = [
            Part(part_number="BRK-1001", name="Front Brake Pad Set",
                 compatible_models=["toyota corolla", "honda civic"], stock_qty=8,
                 reorder_level=3),
            Part(part_number="OIL-5W30", name="Synthetic Oil 5W-30 (5L)",
                 compatible_models=[], stock_qty=2, reorder_level=5),
            Part(part_number="FLT-AIR22", name="Engine Air Filter",
                 compatible_models=["toyota corolla"], stock_qty=12, reorder_level=4),
            Part(part_number="BAT-55R", name="Battery 55R",
                 compatible_models=["honda civic"], stock_qty=0, reorder_level=2),
        ]
        session.add_all(parts)

        tomorrow = (
            datetime.now(timezone.utc).replace(hour=10, minute=0, second=0, microsecond=0)
            + timedelta(days=1)
        )
        session.add(
            Appointment(
                request_id=None, vehicle_id=vehicles[1].id, branch_id=branches[0].id,
                technician_id=technicians[0].id, bay_id=bays[0].id,
                service_type="general", starts_at=tomorrow, duration_minutes=60,
                status="confirmed",
            )
        )
        session.add(
            ServiceRecord(
                vehicle_id=vehicles[0].id,
                work_summary="Synthetic record: replaced front brake pads and flushed brake fluid.",
            )
        )
        session.commit()

        _ingest_sample_documents()
        print("Seed complete.")
        print("  Customer : customer@demo.com / Password123!")
        print("  Advisor  : advisor@demo.com  / Password123!")
        print("  Admin    : admin@demo.com    / Password123!")


def _ingest_sample_documents() -> None:
    if not DOCS_DIR.exists():
        return
    from app.iterations.iteration3.iteration3_rag import upload_document
    from app.database.models import User
    import asyncio

    with Session(engine) as session:
        staff = session.exec(select(User).where(User.role == "admin")).first()
        if staff is None:
            return
        from fastapi import UploadFile
        from io import BytesIO

        for path in sorted(DOCS_DIR.glob("*.txt")):
            data = path.read_bytes()
            file = UploadFile(file=BytesIO(data), filename=path.name)
            try:
                asyncio.run(
                    upload_document(
                        file=file,
                        title=path.stem.replace("_", " ").title(),
                        make="toyota" if "corolla" in path.name else "",
                        model="corolla" if "corolla" in path.name else "",
                        year=None,
                        document_type="manual",
                        user=staff,
                        session=session,
                    )
                )
                print(f"  Ingested {path.name}")
            except Exception as exc:  # pragma: no cover
                print(f"  Skipped {path.name}: {exc}")


if __name__ == "__main__":
    seed()
