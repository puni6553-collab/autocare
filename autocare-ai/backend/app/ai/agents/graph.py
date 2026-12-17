"""LangGraph multi-agent workflow (Iteration 6).

Agents: Coordinator, Intake, Documentation, Maintenance, Parts, Scheduling,
Safety. Safety rules are deterministic and run FIRST; LLM output never
overrides them. Agents only propose actions — backend services validate.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from langgraph.graph import END, START, StateGraph
from sqlmodel import Session, select

if __package__ in (None, ""):  # direct run: python graph.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.ai.agents.state import AgentState
from app.ai.llm import generate, generate_json, llm_available
from app.ai.rag import bm25_index
from app.iterations.iteration3.iteration3_rag import retrieve
from app.iterations.iteration5.iteration5_safety import run_safety_rules
from app.core.config import settings
from app.database.models import Appointment, Part, ServiceBay, Technician
from app.database.session import engine


def _db_session() -> Session:
    return Session(engine)


# ---------------------------------------------------------------- safety node
def safety_node(state: AgentState) -> dict:
    result = run_safety_rules(state.get("customer_concern", ""))
    return {
        "safety": result,
        "escalation_required": result["escalate"],
    }


# --------------------------------------------------------------- intake node
def intake_node(state: AgentState) -> dict:
    concern = state.get("customer_concern", "")
    vehicle = state.get("vehicle", {}) or {}
    if llm_available():
        try:
            data = generate_json(
                "Structure this vehicle service concern into JSON with keys: "
                "symptoms (array), warning_lights (array), noises (array), odours (array), "
                "vibration (string), driving_conditions (string), category "
                "(one of: brakes, steering, engine, electrical, tyres, hvac, other), "
                "follow_up_questions (array of up to 3 clarifying questions).\n\n"
                f"Vehicle: {vehicle}\nConcern: {concern}",
                system="You are an automotive service intake specialist. Be concise.",
            )
            return {"structured_symptoms": data, "follow_up_questions": data.get("follow_up_questions", [])}
        except Exception:
            pass
    words = concern.lower()
    category = "other"
    for key in ("brake", "steer", "engine", "battery", "electri", "tyre", "tire", "aircon", "ac "):
        if key in words:
            category = {"brake": "brakes", "steer": "steering", "engine": "engine",
                        "battery": "electrical", "electri": "electrical",
                        "tyre": "tyres", "tire": "tyres",
                        "aircon": "hvac", "ac ": "hvac"}.get(key, key)
            break
    return {
        "structured_symptoms": {
            "symptoms": [s.strip() for s in concern.split(".") if s.strip()][:5],
            "category": category,
            "raw": concern,
        },
        "follow_up_questions": [
            "When did the problem start?",
            "Is it getting worse over time?",
            "Are any warning lights on?",
        ],
    }


# ------------------------------------------------------- documentation node
def documentation_node(state: AgentState) -> dict:
    vehicle = state.get("vehicle", {}) or {}
    concern = state.get("customer_concern", "")
    k = settings.TOP_K
    hits = retrieve(
        concern,
        k,
        vehicle.get("make"),
        vehicle.get("model"),
        vehicle.get("year"),
    )
    if bm25_index.is_built() and not hits:
        hits = bm25_index.search(concern, k=k)
    evidence = [
        {
            "document_id": h["metadata"].get("document_id"),
            "title": h["metadata"].get("title", "Document"),
            "section": h["metadata"].get("section", "General"),
            "snippet": h["text"][:600],
            "score": h["score"],
        }
        for h in hits
    ]
    return {"evidence": evidence}


# ---------------------------------------------------------- maintenance node
def maintenance_node(state: AgentState) -> dict:
    evidence = state.get("evidence", []) or []
    symptoms = state.get("structured_symptoms", {}) or {}
    category = symptoms.get("category", "other")
    if llm_available() and evidence:
        try:
            listing = "\n".join(
                f"- [{e['title']} — {e['section']}] {e['snippet']}" for e in evidence
            )
            data = generate_json(
                "Prepare a maintenance checklist as JSON: {\"items\": [{\"task\": str, "
                "\"source\": str, \"note\": str}]}. Use ONLY the evidence provided for "
                "specifications. Mark items you cannot ground as 'verify against manual'. "
                "Never invent torque values, fluid specs, or intervals.\n\n"
                f"Category: {category}\nEvidence:\n{listing}",
                system="You are a careful maintenance planner.",
            )
            items = data.get("items", [])
            if items:
                return {"checklist": items}
        except Exception:
            pass
    checklist = [
        {
            "task": f"Inspect {category} system for reported concern",
            "source": evidence[0]["title"] if evidence else "workshop procedure",
            "note": "verify against manual",
        },
        {
            "task": "Road test with customer-present symptoms where safe",
            "source": "workshop procedure",
            "note": "safety first",
        },
        {
            "task": "Document findings with photos and measurements",
            "source": "workshop procedure",
            "note": "",
        },
    ]
    return {"checklist": checklist}


# ---------------------------------------------------------------- parts node
def parts_node(state: AgentState) -> dict:
    vehicle = state.get("vehicle", {}) or {}
    target = f"{vehicle.get('make', '')} {vehicle.get('model', '')}".strip().lower()
    with _db_session() as session:
        parts = session.exec(select(Part)).all()
        matches = []
        for p in parts:
            compatible = [c.lower() for c in (p.compatible_models or [])]
            if not compatible or any(t in c or c in t for c in compatible for t in [target]):
                matches.append(
                    {
                        "part_number": p.part_number,
                        "name": p.name,
                        "stock_qty": p.stock_qty,
                        "reorder_level": p.reorder_level,
                        "in_stock": p.stock_qty > 0,
                        "low_stock": p.stock_qty <= p.reorder_level,
                    }
                )
    return {"parts": matches[:8]}


# --------------------------------------------------------- scheduling node
def scheduling_node(state: AgentState) -> dict:
    slots = _next_open_slots(days_ahead=7, limit=5)
    return {"slots": slots}


def _next_open_slots(days_ahead: int = 7, limit: int = 5) -> list[dict]:
    with _db_session() as session:
        technicians = session.exec(select(Technician).where(Technician.active == True)).all()  # noqa: E712
        bays = session.exec(select(ServiceBay)).all()
        booked = session.exec(
            select(Appointment).where(Appointment.status.in_(["confirmed", "proposed"]))
        ).all()
    busy = {
        (a.technician_id, a.starts_at.isoformat())
        for a in booked
        if a.technician_id is not None
    }
    busy_bays = {(a.bay_id, a.starts_at.isoformat()) for a in booked if a.bay_id is not None}
    slots: list[dict] = []
    today = date.today()
    for offset in range(days_ahead):
        day = today + timedelta(days=offset)
        if day.weekday() >= 5:
            continue
        for hour in range(9, 17):
            start = datetime(day.year, day.month, day.day, hour, 0, tzinfo=timezone.utc)
            key = start.isoformat()
            tech = next(
                (t for t in technicians if (t.id, key) not in busy), None
            )
            bay = next((b for b in bays if (b.id, key) not in busy_bays), None)
            if tech and bay:
                slots.append(
                    {
                        "starts_at": key,
                        "technician_id": tech.id,
                        "bay_id": bay.id,
                        "branch_id": tech.branch_id,
                    }
                )
                busy.add((tech.id, key))
                busy_bays.add((bay.id, key))
                if len(slots) >= limit:
                    return slots
    return slots


# --------------------------------------------------------- coordinator node
def coordinator_node(state: AgentState) -> dict:
    if state.get("escalation_required"):
        safety = state.get("safety", {})
        return {
            "proposal": {
                "type": "escalation",
                "severity": safety.get("severity"),
                "matched_rules": safety.get("matched_rules", []),
                "message": safety.get("customer_message", ""),
                "action": "Human advisor review required before any booking or advice.",
                "agents_run": ["safety"],
            }
        }

    proposal: dict = {
        "type": "service_proposal",
        "concern": state.get("customer_concern", ""),
        "vehicle": state.get("vehicle", {}),
        "structured_symptoms": state.get("structured_symptoms", {}),
        "follow_up_questions": state.get("follow_up_questions", []),
        "checklist": state.get("checklist", []),
        "parts": state.get("parts", []),
        "proposed_slots": state.get("slots", []),
        "evidence_count": len(state.get("evidence", [])),
        "disclaimer": (
            "AI-proposed plan only. Not a diagnosis. Backend validates booking, "
            "inventory, and permissions before any action."
        ),
        "agents_run": [
            "safety", "intake", "documentation", "maintenance", "parts", "scheduling",
            "coordinator",
        ],
    }

    if llm_available() and state.get("evidence"):
        try:
            summary = generate(
                "Write a short customer-facing summary (max 120 words) of this service "
                "proposal. Cite nothing you cannot support from the checklist. "
                "Do not diagnose.\n\n"
                f"Concern: {proposal['concern']}\n"
                f"Checklist: {proposal['checklist']}\n"
                f"Slots: {[s['starts_at'] for s in proposal['proposed_slots']][:3]}",
                system="You are a service advisor assistant.",
            )
            proposal["summary"] = summary
        except Exception:
            proposal["summary"] = ""
    else:
        proposal["summary"] = (
            f"Proposal for: {proposal['concern'][:160]} — "
            f"{len(proposal['checklist'])} checklist items, "
            f"{len(proposal['proposed_slots'])} slots proposed."
        )
    return {"proposal": proposal}


def _route_after_safety(state: AgentState) -> str:
    return "escalate" if state.get("escalation_required") else "continue"


def build_graph():
    g = StateGraph(AgentState)
    g.add_node("safety", safety_node)
    g.add_node("intake", intake_node)
    g.add_node("documentation", documentation_node)
    g.add_node("maintenance", maintenance_node)
    g.add_node("parts", parts_node)
    g.add_node("scheduling", scheduling_node)
    g.add_node("coordinator", coordinator_node)

    g.add_edge(START, "safety")
    g.add_conditional_edges(
        "safety",
        _route_after_safety,
        {"escalate": "coordinator", "continue": "intake"},
    )
    g.add_edge("intake", "documentation")
    g.add_edge("documentation", "maintenance")
    g.add_edge("maintenance", "parts")
    g.add_edge("parts", "scheduling")
    g.add_edge("scheduling", "coordinator")
    g.add_edge("coordinator", END)
    return g.compile()


_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


def run_workflow(initial: AgentState) -> AgentState:
    result = get_graph().invoke(initial)
    return result


if __name__ == "__main__":
    print(f"agent graph OK — {sorted(get_graph().nodes)}")
