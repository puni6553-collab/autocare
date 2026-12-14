"""Typed LangGraph state for the multi-agent workflow (Iteration 6)."""

from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    request_id: int | None
    customer_concern: str
    vehicle: dict[str, Any]
    structured_symptoms: dict[str, Any]
    follow_up_questions: list[str]
    evidence: list[dict[str, Any]]
    checklist: list[dict[str, Any]]
    parts: list[dict[str, Any]]
    slots: list[dict[str, Any]]
    safety: dict[str, Any]
    escalation_required: bool
    proposal: dict[str, Any]
    messages: list[dict[str, str]]
