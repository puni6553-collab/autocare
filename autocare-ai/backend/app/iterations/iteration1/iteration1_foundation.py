"""Iteration 1 — Foundation and User Roles.

FastAPI app foundation: registration/login, JWT sessions, RBAC permissions,
and role-specific layout configuration (customer vs staff).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

if __package__ in (None, ""):  # direct run: python iteration1_foundation.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.core.permissions import is_staff, permissions_for
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.database.models import Customer, User
from app.database.session import get_session
from app.schemas import LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/api", tags=["iteration1-foundation"])

VALID_ROLES = {"customer", "advisor", "technician", "inventory", "admin"}

CUSTOMER_NAV = [
    {"id": "vehicles", "label": "My Vehicles", "path": "/vehicles"},
    {"id": "requests", "label": "Service Requests", "path": "/requests"},
    {"id": "assistant", "label": "AI Assistant", "path": "/assistant"},
    {"id": "bookings", "label": "My Bookings", "path": "/bookings"},
]

STAFF_NAV = [
    {"id": "requests", "label": "Service Requests", "path": "/staff/requests"},
    {"id": "safety", "label": "Safety Escalations", "path": "/staff/safety"},
    {"id": "agents", "label": "Agent Proposals", "path": "/staff/agents"},
    {"id": "bookings", "label": "Schedule", "path": "/staff/bookings"},
    {"id": "inventory", "label": "Inventory", "path": "/staff/inventory"},
    {"id": "dashboard", "label": "Dashboard", "path": "/staff/dashboard"},
]


def _token_for(user: User) -> TokenOut:
    return TokenOut(access_token=create_access_token(user.id, user.role), user=UserOut.model_validate(user))


@router.post("/auth/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterIn, session: Session = Depends(get_session)):
    role = payload.role if payload.role in VALID_ROLES else "customer"
    exists = session.exec(select(User).where(User.email == payload.email.lower())).first()
    if exists:
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(
        name=payload.name,
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role=role,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    if role == "customer":
        session.add(Customer(user_id=user.id, phone=payload.phone, address=payload.address))
        session.commit()
    return _token_for(user)


@router.post("/auth/login", response_model=TokenOut)
def login(payload: LoginIn, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == payload.email.lower())).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return _token_for(user)


@router.get("/users/me", response_model=UserOut)
def users_me(user: User = Depends(get_current_user)):
    return user


@router.get("/layout/config")
def layout_config(user: User = Depends(get_current_user)):
    """Deliverable of Iteration 1: role-specific application access."""
    staff = is_staff(user.role)
    return {
        "role": user.role,
        "is_staff": staff,
        "area": "staff" if staff else "customer",
        "nav": STAFF_NAV if staff else CUSTOMER_NAV,
        "permissions": permissions_for(user.role),
    }


if __name__ == "__main__":
    print(f"iteration1 router OK — {len(router.routes)} routes")
