"""Iteration 5 — Safety Red-Flag System.

Deterministic symptom rules run BEFORE any LLM/agent workflow. LLM output must
never override these rules. Configured high-risk symptoms create escalation
records with customer messages and audit entries.

NOTE FOR REAL-WORLD USE: these rules must be reviewed by qualified automotive
professionals before deployment. This prototype is not a diagnostic tool.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

if __package__ in (None, ""):  # direct run: python iteration5_safety.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.core.permissions import ensure_staff, get_customer_for_user, is_staff
from app.core.security import get_current_user
from app.database.models import AuditLog, SafetyAssessment, ServiceRequest, User
from app.database.session import get_session
from app.schemas import EscalationResolve, SafetyAssessmentOut

router = APIRouter(prefix="/api", tags=["iteration5-safety"])

RULES: list[dict] = [
    {
        "id": "brake_failure",
        "label": "Reported brake failure",
        "keywords": [
            "brake failure", "brakes failed", "no brakes", "brakes not working",
            "lost brakes", "brake pedal goes to floor", "can't stop", "cannot stop",
        ],
        "severity": "critical",
        "message": (
            "Your report mentions a possible brake problem. Do not drive this vehicle. "
            "Please arrange towing and a human advisor will contact you."
        ),
    },
    {
        "id": "steering_loss",
        "label": "Reported steering loss",
        "keywords": [
            "steering loss", "lost steering", "steering not working", "steering wheel won't turn",
            "can't steer", "cannot steer", "steering locked",
        ],
        "severity": "critical",
        "message": (
            "Your report mentions a possible steering problem. Do not drive this vehicle. "
            "Please arrange towing and a human advisor will contact you."
        ),
    },
    {
        "id": "smoke_fire",
        "label": "Smoke or fire",
        "keywords": ["smoke", "fire", "flames", "burning smell under hood", "engine on fire"],
        "severity": "critical",
        "message": (
            "If there is smoke or fire, move away from the vehicle and call emergency services. "
            "Do not attempt to drive it. An advisor will contact you."
        ),
    },
    {
        "id": "fuel_smell",
        "label": "Strong fuel smell",
        "keywords": ["smell of fuel", "fuel smell", "gasoline smell", "petrol smell", "fuel leak"],
        "severity": "high",
        "message": (
            "A strong fuel smell can indicate a leak. Avoid starting the vehicle and keep it "
            "away from ignition sources. An advisor will contact you."
        ),
    },
    {
        "id": "severe_overheat",
        "label": "Severe overheating",
        "keywords": [
            "overheating", "overheat", "temperature warning", "engine temperature",
            "steam from engine", "boiling coolant",
        ],
        "severity": "high",
        "message": (
            "Your report mentions overheating. Stop driving safely as soon as possible, let the "
            "engine cool, and do not open the coolant cap while hot. An advisor will contact you."
        ),
    },
]

SEVERITY_ORDER = {"none": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def run_safety_rules(text: str) -> dict:
    """Deterministic rule engine — no LLM involved. Used by the API and agents."""
    haystack = (text or "").lower()
    matched: list[dict] = []
    for rule in RULES:
        hits = [kw for kw in rule["keywords"] if kw in haystack]
        if hits:
            matched.append(
                {"id": rule["id"], "label": rule["label"], "severity": rule["severity"],
                 "matched_keywords": hits, "message": rule["message"]}
            )
    severity = "none"
    for m in matched:
        if SEVERITY_ORDER[m["severity"]] > SEVERITY_ORDER[severity]:
            severity = m["severity"]
    return {
        "severity": severity,
        "matched_rules": [m["id"] for m in matched],
        "matched": matched,
        "escalate": bool(matched),
        "customer_message": matched[0]["message"] if matched else "",
    }


def _audit(session: Session, actor_id: int | None, action: str, entity_type: str,
           entity_id: int | None, detail: str = "") -> None:
    session.add(
        AuditLog(actor_id=actor_id, action=action, entity_type=entity_type,
                 entity_id=entity_id, detail=detail)
    )


@router.post("/service-requests/{request_id}/assess", response_model=SafetyAssessmentOut)
def assess_request(
    request_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Run deterministic red-flag rules against a service request."""
    request = session.get(ServiceRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if not is_staff(user.role):
        profile = get_customer_for_user(session, user)
        if profile is None or profile.id != request.customer_id:
            raise HTTPException(status_code=403, detail="Not your request")

    text = " ".join(
        [
            request.description,
            request.warning_lights,
            request.noises,
            request.odours,
            request.vibration,
            request.driving_conditions,
        ]
    )
    result = run_safety_rules(text)

    assessment = SafetyAssessment(
        request_id=request.id,
        severity=result["severity"],
        matched_rules=result["matched_rules"],
        escalation_status="open" if result["escalate"] else "none",
        customer_message=result["customer_message"],
    )
    session.add(assessment)
    if result["escalate"]:
        request.status = "triaged"
        session.add(request)
    _audit(
        session, user.id, "safety.assess", "service_request", request.id,
        f"severity={result['severity']} rules={','.join(result['matched_rules']) or '-'}",
    )
    session.commit()
    session.refresh(assessment)
    return assessment


@router.get("/safety/escalations")
def list_escalations(
    user: User = Depends(get_current_user), session: Session = Depends(get_session)
):
    ensure_staff(user)
    rows = session.exec(
        select(SafetyAssessment)
        .where(SafetyAssessment.escalation_status == "open")
        .order_by(SafetyAssessment.created_at.desc())
    ).all()
    out = []
    for a in rows:
        request = session.get(ServiceRequest, a.request_id)
        out.append(
            {
                "assessment": SafetyAssessmentOut.model_validate(a).model_dump(),
                "request": {
                    "id": request.id if request else None,
                    "description": request.description if request else "",
                    "status": request.status if request else "",
                    "vehicle_id": request.vehicle_id if request else None,
                },
            }
        )
    return out


@router.get("/safety/rules")
def list_rules(user: User = Depends(get_current_user)):
    return [
        {"id": r["id"], "label": r["label"], "severity": r["severity"], "keywords": r["keywords"]}
        for r in RULES
    ]


@router.post("/safety/escalations/{assessment_id}/resolve", response_model=SafetyAssessmentOut)
def resolve_escalation(
    assessment_id: int,
    payload: EscalationResolve,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    ensure_staff(user)
    assessment = session.get(SafetyAssessment, assessment_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    assessment.escalation_status = payload.resolution
    if payload.customer_message:
        assessment.customer_message = payload.customer_message
    session.add(assessment)
    _audit(session, user.id, "safety.resolve", "safety_assessment", assessment.id,
           payload.resolution)
    session.commit()
    session.refresh(assessment)
    return assessment


if __name__ == "__main__":
    print(f"iteration5 router OK — {len(router.routes)} routes, {len(RULES)} safety rules")
