from fastapi import HTTPException, status
from sqlmodel import Session, select

if __package__ in (None, ""):  # direct run: python permissions.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.core.security import STAFF_ROLES, get_current_user  # noqa: F401  (re-export)
from app.database.models import Customer, User

ROLE_PERMISSIONS: dict[str, dict[str, list[str]]] = {
    "customer": {
        "read:own": ["vehicles", "service_requests", "appointments", "documents_public"],
        "write:own": ["vehicles", "service_requests", "appointments"],
        "ai:query": ["assistant"],
    },
    "advisor": {
        "read": ["vehicles", "service_requests", "appointments", "safety", "documents"],
        "write": ["service_requests", "appointments", "safety"],
        "ai:query": ["assistant"],
    },
    "technician": {
        "read": ["service_requests", "appointments", "service_records"],
        "write": ["service_records"],
        "ai:query": ["assistant"],
    },
    "inventory": {
        "read": ["parts"],
        "write": ["parts"],
        "ai:query": ["assistant"],
    },
    "admin": {
        "read": ["*"],
        "write": ["*"],
        "ai:query": ["assistant"],
    },
}


def permissions_for(role: str) -> dict[str, list[str]]:
    return ROLE_PERMISSIONS.get(role, {})


def is_staff(role: str) -> bool:
    return role in STAFF_ROLES


def ensure_customer_of(user: User, customer: Customer | None) -> None:
    if customer is None or customer.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")


def ensure_staff(user: User) -> None:
    if not is_staff(user.role):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Staff only")


def get_customer_for_user(session: Session, user: User) -> Customer | None:
    return session.exec(select(Customer).where(Customer.user_id == user.id)).first()


if __name__ == "__main__":
    for role in ROLE_PERMISSIONS:
        print(f"{role}: staff={is_staff(role)} perms={sorted(permissions_for(role))}")
