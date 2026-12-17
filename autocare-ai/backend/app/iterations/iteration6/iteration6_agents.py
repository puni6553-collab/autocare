"""Iteration 6 — LangGraph Multi-Agent Workflow.

Coordinator, Intake, Documentation, Maintenance, Parts, Scheduling and Safety
agents with typed state and limited tools. Deterministic safety rules run
first. Deliverable: a structured service proposal.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

if __package__ in (None, ""):  # direct run: python iteration6_agents.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.ai.agents.graph import run_workflow
from app.core.permissions import is_staff
from app.core.security import get_current_user
from app.database.models import AuditLog, ServiceRequest, User, Vehicle
from app.database.session import get_session
from app.iterations.iteration5.iteration5_safety import run_safety_rules
from app.schemas import ProposalIn

router = APIRouter(prefix="/api", tags=["iteration6-agents"])


@router.post("/assistant/proposal")
def create_proposal(
    payload: ProposalIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Run the multi-agent workflow and return a structured service proposal."""
    concern = payload.concern
    vehicle_info: dict = {}
    request_id = payload.request_id

    if request_id is not None:
        request = session.get(ServiceRequest, request_id)
        if request is None:
            raise HTTPException(status_code=404, detail="Request not found")
        if not is_staff(user.role):
            from app.core.permissions import get_customer_for_user

            profile = get_customer_for_user(session, user)
            if profile is None or profile.id != request.customer_id:
                raise HTTPException(status_code=403, detail="Not your request")
        concern = concern or request.description
        vehicle = session.get(Vehicle, request.vehicle_id)
        if vehicle:
            vehicle_info = {
                "make": vehicle.make,
                "model": vehicle.model,
                "year": vehicle.year,
                "registration_no": vehicle.registration_no,
                "vehicle_id": vehicle.id,
            }
        # Persist a fresh safety assessment before agents run (rules first).
        safety = run_safety_rules(
            " ".join(
                [
                    request.description, request.warning_lights, request.noises,
                    request.odours, request.vibration, request.driving_conditions,
                ]
            )
        )
    else:
        concern = (payload.concern or "").strip()
        safety = run_safety_rules(concern)
        vehicle_info = {
            k: v
            for k, v in (
                ("make", payload.make),
                ("model", payload.model),
                ("year", payload.year),
            )
            if v
        }

    if not concern:
        raise HTTPException(status_code=422, detail="concern or request_id is required")

    if payload.vehicle_id and not vehicle_info:
        vehicle = session.get(Vehicle, payload.vehicle_id)
        if vehicle:
            vehicle_info = {
                "make": vehicle.make,
                "model": vehicle.model,
                "year": vehicle.year,
                "vehicle_id": vehicle.id,
            }

    initial_state = {
        "request_id": request_id,
        "customer_concern": concern,
        "vehicle": vehicle_info,
        "messages": [{"role": "user", "content": concern}],
    }

    result = run_workflow(initial_state)

    if safety["escalate"] and request_id is not None:
        from app.database.models import SafetyAssessment

        session.add(
            SafetyAssessment(
                request_id=request_id,
                severity=safety["severity"],
                matched_rules=safety["matched_rules"],
                escalation_status="open",
                customer_message=safety["customer_message"],
            )
        )

    proposal = result.get("proposal", {})
    session.add(
        AuditLog(
            actor_id=user.id,
            action="agent.proposal",
            entity_type="service_request" if request_id else "proposal",
            entity_id=request_id,
            detail=f"type={proposal.get('type')} agents={','.join(proposal.get('agents_run', []))}",
        )
    )
    session.commit()

    return {
        "proposal": proposal,
        "safety": result.get("safety", safety),
        "escalation_required": result.get("escalation_required", safety["escalate"]),
        "trace": {
            "nodes": proposal.get("agents_run", []),
            "evidence": result.get("evidence", []),
            "follow_up_questions": result.get("follow_up_questions", []),
        },
    }


@router.get("/assistant/agents")
def list_agents(user: User = Depends(get_current_user)):
    return [
        {"name": "coordinator", "role": "Delegates and assembles the proposal"},
        {"name": "intake", "role": "Structures customer concerns, asks follow-ups"},
        {"name": "documentation", "role": "Retrieves approved evidence (RAG)"},
        {"name": "maintenance", "role": "Source-grounded maintenance checklist"},
        {"name": "parts", "role": "Catalogue compatibility and stock checks"},
        {"name": "scheduling", "role": "Eligible open slots"},
        {"name": "safety", "role": "Deterministic red-flag rules (runs first)"},
    ]


if __name__ == "__main__":
    print(f"iteration6 router OK — {len(router.routes)} routes")
