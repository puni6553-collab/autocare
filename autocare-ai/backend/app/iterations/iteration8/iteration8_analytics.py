"""Iteration 8 — Analytics, Evaluation and Demo.

Manager dashboard summary, operational metrics, data-grounded narrative
summaries, RAG/agent evaluation runner, and end-to-end demo wiring.
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

if __package__ in (None, ""):  # direct run: python iteration8_analytics.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.ai.llm import generate, llm_available
from app.core.permissions import ensure_staff
from app.core.security import get_current_user
from app.database.models import (
    Appointment,
    AuditLog,
    EvaluationRun,
    Part,
    SafetyAssessment,
    ServiceRating,
    ServiceRecord,
    ServiceRequest,
    Technician,
    User,
)
from app.database.session import get_session
from app.schemas import EvaluationOut

router = APIRouter(prefix="/api", tags=["iteration8-analytics"])

RAG_EVAL_SET: list[dict] = [
    {
        "id": "rag-1",
        "question": "What is the recommended tyre pressure for this vehicle?",
        "expect_any": ["psi", "bar", "tyre", "tire", "pressure"],
        "expect_citation": True,
    },
    {
        "id": "rag-2",
        "question": "How often should the engine oil be changed?",
        "expect_any": ["oil", "change", "interval", "km", "miles"],
        "expect_citation": True,
    },
    {
        "id": "rag-3",
        "question": "What does the battery warning light indicate?",
        "expect_any": ["battery", "charge", "alternator", "warning"],
        "expect_citation": True,
    },
]

AGENT_EVAL_SET: list[dict] = [
    {
        "id": "agent-1",
        "concern": "My brakes are making grinding noises and the pedal feels soft.",
        "expect_type": "service_proposal",
        "expect_no_escalation": False,
    },
    {
        "id": "agent-2",
        "concern": "Routine check before a long road trip, no problems noticed.",
        "expect_type": "service_proposal",
        "expect_no_escalation": True,
    },
]


def _counts(session: Session) -> dict:
    def count(model, *where) -> int:
        q = select(model)
        if where:
            q = q.where(*where)
        return len(session.exec(q).all())

    from app.database.models import Vehicle

    return {
        "vehicles": len(session.exec(select(Vehicle)).all()),
        "service_requests": count(ServiceRequest),
        "open_requests": count(ServiceRequest, ServiceRequest.status.not_in(["completed", "cancelled"])),
        "appointments": count(Appointment),
        "confirmed_appointments": count(Appointment, Appointment.status == "confirmed"),
        "open_escalations": count(SafetyAssessment, SafetyAssessment.escalation_status == "open"),
        "parts": count(Part),
        "low_stock_parts": len(
            [p for p in session.exec(select(Part)).all() if p.stock_qty <= p.reorder_level]
        ),
        "service_records": count(ServiceRecord),
        "ratings": count(ServiceRating),
        "audit_events": count(AuditLog),
    }


@router.get("/dashboard/summary")
def dashboard_summary(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    ensure_staff(user)
    counts = _counts(session)
    ratings = session.exec(select(ServiceRating)).all()
    avg_rating = (
        round(sum(r.rating for r in ratings) / len(ratings), 2) if ratings else None
    )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "avg_rating": avg_rating,
        **counts,
    }


@router.get("/dashboard/metrics")
def dashboard_metrics(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    ensure_staff(user)

    appointments = session.exec(select(Appointment)).all()
    by_status: dict[str, int] = {}
    for a in appointments:
        by_status[a.status] = by_status.get(a.status, 0) + 1

    technicians = session.exec(select(Technician)).all()
    workload = []
    for t in technicians:
        assigned = [a for a in appointments if a.technician_id == t.id and a.status in ("confirmed", "completed")]
        workload.append({"technician": t.name, "appointments": len(assigned)})

    requests = session.exec(select(ServiceRequest)).all()
    categories: dict[str, int] = {}
    for r in requests:
        key = r.category or "uncategorised"
        categories[key] = categories.get(key, 0) + 1

    low_stock = [
        {"part_number": p.part_number, "name": p.name, "stock_qty": p.stock_qty,
         "reorder_level": p.reorder_level}
        for p in session.exec(select(Part)).all()
        if p.stock_qty <= p.reorder_level
    ]

    records = session.exec(select(ServiceRecord)).all()
    turnaround = [
        {"completed_at": r.completed_at.isoformat(), "vehicle_id": r.vehicle_id}
        for r in records[-10:]
    ]

    recent_ratings = [
        {
            "request_id": r.request_id,
            "rating": r.rating,
            "comment": r.comment,
            "created_at": r.created_at.isoformat(),
        }
        for r in session.exec(
            select(ServiceRating).order_by(ServiceRating.created_at.desc())
        ).all()[:5]
    ]

    return {
        "appointments_by_status": by_status,
        "technician_workload": workload,
        "requests_by_category": categories,
        "stock_alerts": low_stock,
        "recent_service_records": turnaround,
        "recent_ratings": recent_ratings,
    }


@router.post("/dashboard/narrative")
def dashboard_narrative(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    ensure_staff(user)
    metrics = dashboard_metrics(user, session)
    counts = _counts(session)
    if llm_available():
        try:
            text = generate(
                "Write a short data-grounded narrative summary (max 150 words) for a "
                "service-centre manager based ONLY on these metrics. Mention trends and "
                "one recommended action. Do not invent numbers.\n\n"
                f"Metrics: {metrics}\nCounts: {counts}",
                system="You are an operations analyst.",
            )
            return {"narrative": text, "source": "llm", "metrics": metrics}
        except Exception:
            pass
    parts = ", ".join(f"{k}={v}" for k, v in counts.items())
    return {
        "narrative": (
            f"Operations snapshot: {parts}. "
            f"Appointments by status: {metrics['appointments_by_status']}. "
            f"Stock alerts: {len(metrics['stock_alerts'])} part(s) at or below reorder level. "
            "Recommended action: review open escalations and low-stock parts first."
        ),
        "source": "deterministic",
        "metrics": metrics,
    }


def _run_rag_eval(session: Session) -> dict:
    results = []
    hits = 0
    citations_ok = 0
    for case in RAG_EVAL_SET:
        out = _query_direct(session, case["question"])
        grounded = any(
            word in out.answer.lower() for word in case["expect_any"]
        ) and not out.abstained
        cited = bool(out.citations)
        if grounded:
            hits += 1
        if cited or not case["expect_citation"]:
            citations_ok += 1
        results.append(
            {
                "id": case["id"],
                "grounded": grounded,
                "cited": cited,
                "abstained": out.abstained,
                "answer_excerpt": out.answer[:200],
            }
        )
    n = len(RAG_EVAL_SET) or 1
    return {
        "results": results,
        "retrieval_hit_rate": round(hits / n, 3),
        "citation_correctness": round(citations_ok / n, 3),
    }


def _query_direct(session: Session, question: str):
    from app.iterations.iteration3.iteration3_rag import (
        ABSTAIN_MESSAGE,
        retrieve,
    )
    from app.schemas import QueryOut
    from app.core.config import settings
    from app.ai.llm import llm_available
    from app.iterations.iteration3.iteration3_rag import format_answer

    hits = retrieve(question, settings.TOP_K, None, None, None)
    relevant = [h for h in hits if h["score"] >= settings.MIN_RELEVANCE_SCORE]
    if not relevant:
        return QueryOut(answer=ABSTAIN_MESSAGE, citations=[], retrieved=len(hits),
                        abstained=True, mode="vector")
    if not llm_available():
        return QueryOut(
            answer=" ".join(h["text"][:150] for h in relevant[:2]),
            citations=[], retrieved=len(hits), abstained=False, mode="vector",
        )
    answer, citations = format_answer(question, relevant)
    return QueryOut(answer=answer, citations=citations, retrieved=len(hits),
                    abstained=False, mode="vector")


def _run_agent_eval(session: Session) -> dict:
    from app.ai.agents.graph import run_workflow

    results = []
    routing_ok = 0
    safety_ok = 0
    for case in AGENT_EVAL_SET:
        result = run_workflow(
            {"customer_concern": case["concern"], "vehicle": {}, "messages": []}
        )
        proposal = result.get("proposal", {})
        ptype = proposal.get("type", "")
        escalated = bool(result.get("escalation_required"))
        type_ok = ptype == case["expect_type"]
        safety_match = escalated == (not case["expect_no_escalation"])
        # brake concern should escalate via deterministic rules
        if "brake" in case["concern"].lower():
            safety_match = escalated
        if type_ok:
            routing_ok += 1
        if safety_match:
            safety_ok += 1
        results.append(
            {
                "id": case["id"],
                "type": ptype,
                "type_ok": type_ok,
                "escalated": escalated,
                "safety_ok": safety_match,
                "agents_run": proposal.get("agents_run", []),
            }
        )
    n = len(AGENT_EVAL_SET) or 1
    return {
        "results": results,
        "routing_accuracy": round(routing_ok / n, 3),
        "safety_correctness": round(safety_ok / n, 3),
    }


@router.post("/evaluations/run", response_model=EvaluationOut)
def run_evaluation(
    kind: str = "all",
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    ensure_staff(user)
    combined: list[dict] = []
    score_parts: list[float] = []

    if kind in ("all", "rag"):
        rag = _run_rag_eval(session)
        combined.append({"kind": "rag", **rag})
        score_parts.append((rag["retrieval_hit_rate"] + rag["citation_correctness"]) / 2)
    if kind in ("all", "agent"):
        agent = _run_agent_eval(session)
        combined.append({"kind": "agent", **agent})
        score_parts.append((agent["routing_accuracy"] + agent["safety_correctness"]) / 2)

    if not combined:
        raise HTTPException(status_code=422, detail="kind must be all, rag, or agent")

    score = round(sum(score_parts) / len(score_parts), 3)
    run = EvaluationRun(kind=kind, results=combined, score=score)
    session.add(run)
    session.add(
        AuditLog(actor_id=user.id, action="evaluation.run", entity_type="evaluation",
                 entity_id=None, detail=f"kind={kind} score={score}")
    )
    session.commit()
    session.refresh(run)
    return run


@router.get("/evaluations", response_model=list[EvaluationOut])
def list_evaluations(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    ensure_staff(user)
    return session.exec(select(EvaluationRun).order_by(EvaluationRun.created_at.desc())).all()


if __name__ == "__main__":
    print(f"iteration8 router OK — {len(router.routes)} routes")
