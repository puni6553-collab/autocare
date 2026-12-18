"""Iteration 2 — Vehicles and Service Requests.

Customer profiles, vehicle CRUD with ownership checks, guided symptom intake,
request status flow, and service history. Deliverable: a customer can register
a vehicle and submit a service request.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

if __package__ in (None, ""):  # direct run: python iteration2_vehicles.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.core.permissions import ensure_staff, get_customer_for_user, is_staff
from app.core.security import get_current_user
from app.database.models import (
    Customer,
    ServiceRating,
    ServiceRecord,
    ServiceRequest,
    User,
    Vehicle,
)
from app.database.session import get_session
from app.schemas import (
    ProfileUpdate,
    RatingIn,
    RatingOut,
    ServiceRequestIn,
    ServiceRequestOut,
    StatusUpdate,
    UserOut,
    VehicleIn,
    VehicleOut,
)

router = APIRouter(prefix="/api", tags=["iteration2-vehicles"])

REQUEST_STATUSES = {"submitted", "triaged", "in_progress", "completed", "cancelled"}


def _customer_or_404(session: Session, user: User) -> Customer:
    customer = get_customer_for_user(session, user)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer profile not found")
    return customer


def _vehicle_owned(session: Session, user: User, vehicle_id: int) -> Vehicle:
    vehicle = session.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    if not is_staff(user.role):
        customer = get_customer_for_user(session, user)
        if customer is None or vehicle.customer_id != customer.id:
            raise HTTPException(status_code=403, detail="Not your vehicle")
    return vehicle


@router.get("/customers/me")
def my_profile(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    customer = get_customer_for_user(session, user)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer profile not found")
    return {
        "id": customer.id,
        "user": UserOut.model_validate(user).model_dump(),
        "phone": customer.phone,
        "address": customer.address,
    }


@router.patch("/customers/me")
def update_profile(
    payload: ProfileUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    customer = _customer_or_404(session, user)
    if payload.phone is not None:
        customer.phone = payload.phone
    if payload.address is not None:
        customer.address = payload.address
    session.add(customer)
    session.commit()
    session.refresh(customer)
    return {"phone": customer.phone, "address": customer.address}


@router.post("/vehicles", response_model=VehicleOut, status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    customer = _customer_or_404(session, user)
    vehicle = Vehicle(customer_id=customer.id, **payload.model_dump())
    session.add(vehicle)
    session.commit()
    session.refresh(vehicle)
    return vehicle


@router.get("/vehicles", response_model=list[VehicleOut])
def list_vehicles(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    if is_staff(user.role):
        return session.exec(select(Vehicle)).all()
    customer = _customer_or_404(session, user)
    return session.exec(select(Vehicle).where(Vehicle.customer_id == customer.id)).all()


@router.get("/vehicles/{vehicle_id}", response_model=VehicleOut)
def get_vehicle(
    vehicle_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    return _vehicle_owned(session, user, vehicle_id)


@router.patch("/vehicles/{vehicle_id}", response_model=VehicleOut)
def update_vehicle(
    vehicle_id: int,
    payload: VehicleIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    vehicle = _vehicle_owned(session, user, vehicle_id)
    for key, value in payload.model_dump().items():
        setattr(vehicle, key, value)
    session.add(vehicle)
    session.commit()
    session.refresh(vehicle)
    return vehicle


@router.get("/vehicles/{vehicle_id}/history")
def vehicle_history(
    vehicle_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    _vehicle_owned(session, user, vehicle_id)
    records = session.exec(
        select(ServiceRecord).where(ServiceRecord.vehicle_id == vehicle_id)
    ).all()
    return [
        {
            "id": r.id,
            "work_summary": r.work_summary,
            "completed_at": r.completed_at.isoformat(),
            "appointment_id": r.appointment_id,
        }
        for r in records
    ]


@router.post("/service-requests", response_model=ServiceRequestOut, status_code=201)
def create_service_request(
    payload: ServiceRequestIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    customer = _customer_or_404(session, user)
    vehicle = session.get(Vehicle, payload.vehicle_id)
    if vehicle is None or vehicle.customer_id != customer.id:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    description = payload.description.strip()
    if not description:
        raise HTTPException(status_code=422, detail="Description is required")
    summary = _intake_summary(payload)
    request = ServiceRequest(
        vehicle_id=vehicle.id,
        customer_id=customer.id,
        summary=summary,
        **payload.model_dump(exclude={"vehicle_id"}),
    )
    session.add(request)
    session.commit()
    session.refresh(request)
    return request


def _intake_summary(payload: ServiceRequestIn) -> str:
    """Structured summary of the guided intake without claiming a diagnosis."""
    parts = [f"Concern: {payload.description.strip()}"]
    for label, value in (
        ("Warning lights", payload.warning_lights),
        ("Noises", payload.noises),
        ("Odours", payload.odours),
        ("Vibration", payload.vibration),
        ("Driving conditions", payload.driving_conditions),
    ):
        if value.strip():
            parts.append(f"{label}: {value.strip()}")
    parts.append("Summary is informational only and is not a diagnosis.")
    return " | ".join(parts)


@router.get("/service-requests", response_model=list[ServiceRequestOut])
def list_service_requests(
    user: User = Depends(get_current_user), session: Session = Depends(get_session)
):
    if is_staff(user.role):
        return session.exec(select(ServiceRequest)).all()
    customer = _customer_or_404(session, user)
    return session.exec(
        select(ServiceRequest).where(ServiceRequest.customer_id == customer.id)
    ).all()


@router.get("/service-requests/{request_id}", response_model=ServiceRequestOut)
def get_service_request(
    request_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    request = session.get(ServiceRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if not is_staff(user.role):
        customer = get_customer_for_user(session, user)
        if customer is None or request.customer_id != customer.id:
            raise HTTPException(status_code=403, detail="Not your request")
    return request


@router.patch("/service-requests/{request_id}/status", response_model=ServiceRequestOut)
def update_status(
    request_id: int,
    payload: StatusUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    ensure_staff(user)
    if payload.status not in REQUEST_STATUSES:
        raise HTTPException(status_code=422, detail=f"Invalid status: {payload.status}")
    request = session.get(ServiceRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    request.status = payload.status
    if payload.summary is not None:
        request.summary = payload.summary
    session.add(request)
    session.commit()
    session.refresh(request)
    return request


def _owned_request(session: Session, user: User, request_id: int) -> ServiceRequest:
    request = session.get(ServiceRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if not is_staff(user.role):
        customer = get_customer_for_user(session, user)
        if customer is None or request.customer_id != customer.id:
            raise HTTPException(status_code=403, detail="Not your request")
    return request


def _rating_for(session: Session, request_id: int) -> ServiceRating | None:
    return session.exec(
        select(ServiceRating).where(ServiceRating.request_id == request_id)
    ).first()


@router.post(
    "/service-requests/{request_id}/rating",
    response_model=RatingOut,
    status_code=status.HTTP_201_CREATED,
)
def create_rating(
    request_id: int,
    payload: RatingIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if is_staff(user.role):
        raise HTTPException(
            status_code=403, detail="Only customers can rate service requests"
        )
    request = _owned_request(session, user, request_id)
    if request.status != "completed":
        raise HTTPException(
            status_code=409, detail="Only completed requests can be rated"
        )
    if _rating_for(session, request.id) is not None:
        raise HTTPException(status_code=409, detail="This request is already rated")
    customer = get_customer_for_user(session, user)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer profile not found")
    rating = ServiceRating(
        request_id=request.id,
        customer_id=customer.id,
        rating=payload.rating,
        comment=payload.comment.strip(),
    )
    session.add(rating)
    session.commit()
    session.refresh(rating)
    return rating


@router.get("/service-requests/{request_id}/rating", response_model=RatingOut)
def read_rating(
    request_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    _owned_request(session, user, request_id)
    rating = _rating_for(session, request_id)
    if rating is None:
        raise HTTPException(status_code=404, detail="Rating not found")
    return rating


@router.get("/ratings", response_model=list[RatingOut])
def list_ratings(
    user: User = Depends(get_current_user), session: Session = Depends(get_session)
):
    if is_staff(user.role):
        return session.exec(select(ServiceRating)).all()
    customer = _customer_or_404(session, user)
    return session.exec(
        select(ServiceRating).where(ServiceRating.customer_id == customer.id)
    ).all()


if __name__ == "__main__":
    print(f"iteration2 router OK — {len(router.routes)} routes")
