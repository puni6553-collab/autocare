"""Iteration 7 — Booking, Inventory and Human Approval.

Availability by branch/technician skill/bay/duration, booking confirmation with
transactional recheck (no double booking), rescheduling, cancellation, parts
catalogue with stock checks, staff approval for exceptions, and audit trail.
Agents only propose; backend validates and executes.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlmodel import Session, select

if __package__ in (None, ""):  # direct run: python iteration7_booking.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.core.permissions import ensure_staff, is_staff
from app.core.security import get_current_user
from app.database.models import (
    Appointment,
    AuditLog,
    Customer,
    Part,
    ServiceBay,
    ServiceRecord,
    Technician,
    User,
    Vehicle,
)
from app.database.session import get_session
from app.schemas import AppointmentIn, AppointmentOut, PartOut, StockAdjustIn

router = APIRouter(prefix="/api", tags=["iteration7-booking"])

OPEN_HOUR, CLOSE_HOUR = 9, 17


class PartIn(BaseModel):
    part_number: str
    name: str
    compatible_models: list[str] = []
    stock_qty: int = 0
    reorder_level: int = 3


def _audit(session: Session, actor_id: int, action: str, entity_type: str,
           entity_id: int | None, detail: str = "") -> None:
    session.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type,
                         entity_id=entity_id, detail=detail))


def _skill_match(technician: Technician, service_type: str) -> bool:
    skills = [s.lower() for s in (technician.skills or [])]
    if not skills or "general" in skills:
        return True
    target = service_type.lower()
    return any(target in s or s in target for s in skills)


def _busy_slots(session: Session, day: date) -> tuple[set, set]:
    start = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    rows = session.exec(
        select(Appointment).where(
            Appointment.status.in_(["confirmed", "proposed"]),
            Appointment.starts_at >= start,
            Appointment.starts_at < end,
        )
    ).all()
    tech_busy = {(a.technician_id, a.starts_at.isoformat()) for a in rows}
    bay_busy = {(a.bay_id, a.starts_at.isoformat()) for a in rows}
    return tech_busy, bay_busy


def _open_slots_for_day(
    session: Session, day: date, branch_id: int, service_type: str
) -> list[dict]:
    technicians = session.exec(
        select(Technician).where(Technician.active == True, Technician.branch_id == branch_id)  # noqa: E712
    ).all()
    bays = session.exec(select(ServiceBay).where(ServiceBay.branch_id == branch_id)).all()
    tech_busy, bay_busy = _busy_slots(session, day)
    slots: list[dict] = []
    if day.weekday() >= 5 or not technicians or not bays:
        return slots
    for hour in range(OPEN_HOUR, CLOSE_HOUR):
        start = datetime(day.year, day.month, day.day, hour, 0, tzinfo=timezone.utc)
        key = start.isoformat()
        tech = next(
            (t for t in technicians
             if _skill_match(t, service_type) and (t.id, key) not in tech_busy),
            None,
        )
        bay = next((b for b in bays if (b.id, key) not in bay_busy), None)
        if tech and bay:
            slots.append(
                {
                    "starts_at": key,
                    "technician_id": tech.id,
                    "bay_id": bay.id,
                    "branch_id": branch_id,
                }
            )
            tech_busy.add((tech.id, key))
            bay_busy.add((bay.id, key))
    return slots


@router.get("/appointments/availability")
def availability(
    date_str: str = Query(..., alias="date"),
    branch_id: int = 1,
    service_type: str = "general",
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    try:
        day = date.fromisoformat(date_str)
    except ValueError:
        raise HTTPException(status_code=422, detail="date must be YYYY-MM-DD")
    return {
        "date": date_str,
        "branch_id": branch_id,
        "service_type": service_type,
        "slots": _open_slots_for_day(session, day, branch_id, service_type),
    }


def _conflict(session: Session, technician_id: int | None, bay_id: int | None,
              starts_at: datetime, exclude_id: int | None = None) -> bool:
    q = select(Appointment).where(
        Appointment.status.in_(["confirmed", "proposed"]),
        Appointment.starts_at == starts_at,
    )
    if exclude_id:
        q = q.where(Appointment.id != exclude_id)
    for a in session.exec(q).all():
        if technician_id and a.technician_id == technician_id:
            return True
        if bay_id and a.bay_id == bay_id:
            return True
    return False


@router.post("/appointments/proposals", response_model=AppointmentOut, status_code=201)
def create_proposal(
    payload: AppointmentIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Create a proposed appointment (agent/customer proposal; not yet confirmed)."""
    if not is_staff(user.role):
        customer = session.exec(select(Customer).where(Customer.user_id == user.id)).first()
        if customer is None:
            raise HTTPException(status_code=404, detail="Customer profile not found")
        if payload.vehicle_id:
            vehicle = session.get(Vehicle, payload.vehicle_id)
            if vehicle is None or vehicle.customer_id != customer.id:
                raise HTTPException(status_code=404, detail="Vehicle not found")

    slots = _open_slots_for_day(
        session, payload.starts_at.date(), payload.branch_id, payload.service_type
    )
    match = next((s for s in slots if s["starts_at"] == payload.starts_at.isoformat()), None)
    if match is None:
        raise HTTPException(status_code=409, detail="Slot not available")

    appointment = Appointment(
        request_id=payload.request_id,
        vehicle_id=payload.vehicle_id,
        branch_id=payload.branch_id,
        technician_id=match["technician_id"],
        bay_id=match["bay_id"],
        service_type=payload.service_type,
        starts_at=payload.starts_at,
        duration_minutes=payload.duration_minutes,
        status="proposed",
    )
    session.add(appointment)
    _audit(session, user.id, "appointment.propose", "appointment", None,
           f"starts_at={payload.starts_at.isoformat()}")
    session.commit()
    session.refresh(appointment)
    return appointment


@router.post("/appointments/{appointment_id}/confirm", response_model=AppointmentOut)
def confirm_appointment(
    appointment_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Confirm with transactional recheck to prevent double booking."""
    appointment = session.get(Appointment, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if not is_staff(user.role):
        customer = session.exec(select(Customer).where(Customer.user_id == user.id)).first()
        vehicle = (
            session.get(Vehicle, appointment.vehicle_id)
            if appointment.vehicle_id
            else None
        )
        if customer is None or vehicle is None or vehicle.customer_id != customer.id:
            raise HTTPException(status_code=403, detail="Not your appointment")

    if appointment.status == "confirmed":
        raise HTTPException(status_code=409, detail="Already confirmed")
    if _conflict(session, appointment.technician_id, appointment.bay_id, appointment.starts_at,
                 exclude_id=appointment.id):
        appointment.status = "conflict"
        session.add(appointment)
        _audit(session, user.id, "appointment.conflict", "appointment", appointment.id)
        session.commit()
        raise HTTPException(status_code=409, detail="Slot no longer available")

    appointment.status = "confirmed"
    session.add(appointment)
    _audit(session, user.id, "appointment.confirm", "appointment", appointment.id)
    session.commit()
    session.refresh(appointment)
    return appointment


@router.post("/appointments/{appointment_id}/approve", response_model=AppointmentOut)
def approve_appointment(
    appointment_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Staff approval for exception/propose flows."""
    ensure_staff(user)
    appointment = session.get(Appointment, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if _conflict(session, appointment.technician_id, appointment.bay_id, appointment.starts_at,
                 exclude_id=appointment.id):
        raise HTTPException(status_code=409, detail="Conflicting appointment exists")
    appointment.status = "confirmed"
    appointment.approved_by = user.id
    session.add(appointment)
    _audit(session, user.id, "appointment.approve", "appointment", appointment.id)
    session.commit()
    session.refresh(appointment)
    return appointment


@router.post("/appointments/{appointment_id}/reschedule", response_model=AppointmentOut)
def reschedule_appointment(
    appointment_id: int,
    payload: AppointmentIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    appointment = session.get(Appointment, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found")
    slots = _open_slots_for_day(
        session, payload.starts_at.date(),
        payload.branch_id or appointment.branch_id, appointment.service_type,
    )
    match = next((s for s in slots if s["starts_at"] == payload.starts_at.isoformat()), None)
    if match is None:
        raise HTTPException(status_code=409, detail="New slot not available")
    appointment.starts_at = payload.starts_at
    appointment.technician_id = match["technician_id"]
    appointment.bay_id = match["bay_id"]
    appointment.duration_minutes = payload.duration_minutes
    session.add(appointment)
    _audit(session, user.id, "appointment.reschedule", "appointment", appointment.id,
           payload.starts_at.isoformat())
    session.commit()
    session.refresh(appointment)
    return appointment


@router.post("/appointments/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_appointment(
    appointment_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    appointment = session.get(Appointment, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found")
    appointment.status = "cancelled"
    session.add(appointment)
    _audit(session, user.id, "appointment.cancel", "appointment", appointment.id)
    session.commit()
    session.refresh(appointment)
    return appointment


@router.post("/appointments/{appointment_id}/complete", response_model=AppointmentOut)
def complete_appointment(
    appointment_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Staff completes work and writes a service record (history for Iteration 2)."""
    ensure_staff(user)
    appointment = session.get(Appointment, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.status != "confirmed":
        raise HTTPException(status_code=409, detail="Only confirmed appointments can complete")
    appointment.status = "completed"
    session.add(appointment)
    if appointment.vehicle_id:
        session.add(
            ServiceRecord(
                vehicle_id=appointment.vehicle_id,
                appointment_id=appointment.id,
                work_summary=f"Completed {appointment.service_type} service",
            )
        )
    _audit(session, user.id, "appointment.complete", "appointment", appointment.id)
    session.commit()
    session.refresh(appointment)
    return appointment


@router.get("/appointments", response_model=list[AppointmentOut])
def list_appointments(
    user: User = Depends(get_current_user), session: Session = Depends(get_session)
):
    if is_staff(user.role):
        return session.exec(select(Appointment).order_by(Appointment.starts_at)).all()
    customer = session.exec(select(Customer).where(Customer.user_id == user.id)).first()
    if customer is None:
        return []
    vehicle_ids = [
        v.id for v in session.exec(select(Vehicle).where(Vehicle.customer_id == customer.id)).all()
    ]
    return session.exec(
        select(Appointment)
        .where(Appointment.vehicle_id.in_(vehicle_ids))
        .order_by(Appointment.starts_at)
    ).all()


# ------------------------------------------------------------------ inventory
@router.get("/parts", response_model=list[PartOut])
def list_parts(
    user: User = Depends(get_current_user), session: Session = Depends(get_session)
):
    return session.exec(select(Part).order_by(Part.name)).all()


@router.get("/parts/low-stock", response_model=list[PartOut])
def low_stock(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    parts = session.exec(select(Part)).all()
    return [p for p in parts if p.stock_qty <= p.reorder_level]


@router.post("/parts", response_model=PartOut, status_code=201)
def create_part(
    payload: PartIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    ensure_staff(user)
    if user.role not in ("inventory", "admin", "advisor"):
        raise HTTPException(status_code=403, detail="Inventory permission required")
    part = Part(**payload.model_dump())
    session.add(part)
    _audit(session, user.id, "part.create", "part", None, part.part_number)
    session.commit()
    session.refresh(part)
    return part


@router.post("/parts/{part_id}/adjust", response_model=PartOut)
def adjust_stock(
    part_id: int,
    payload: StockAdjustIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if user.role not in ("inventory", "admin"):
        raise HTTPException(status_code=403, detail="Inventory permission required")
    part = session.get(Part, part_id)
    if part is None:
        raise HTTPException(status_code=404, detail="Part not found")
    new_qty = part.stock_qty + payload.delta
    if new_qty < 0:
        raise HTTPException(status_code=409, detail="Stock cannot go negative")
    part.stock_qty = new_qty
    session.add(part)
    _audit(session, user.id, "part.adjust", "part", part.id,
           f"delta={payload.delta} reason={payload.reason}")
    session.commit()
    session.refresh(part)
    return part


if __name__ == "__main__":
    print(f"iteration7 router OK — {len(router.routes)} routes")
