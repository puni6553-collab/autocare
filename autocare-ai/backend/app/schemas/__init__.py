from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator


class RegisterIn(BaseModel):
    name: str
    email: str
    password: str = Field(min_length=6)
    role: str = "customer"
    phone: str = ""
    address: str = ""


class LoginIn(BaseModel):
    email: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str

    model_config = {"from_attributes": True}


class ProfileUpdate(BaseModel):
    phone: str | None = None
    address: str | None = None


class VehicleIn(BaseModel):
    make: str
    model: str
    year: int
    registration_no: str = ""
    odometer: int = 0


class VehicleOut(VehicleIn):
    id: int
    customer_id: int

    model_config = {"from_attributes": True}


class ServiceRequestIn(BaseModel):
    vehicle_id: int
    description: str
    warning_lights: str = ""
    noises: str = ""
    odours: str = ""
    vibration: str = ""
    driving_conditions: str = ""


class ServiceRequestOut(BaseModel):
    id: int
    vehicle_id: int
    customer_id: int
    description: str
    warning_lights: str
    noises: str
    odours: str
    vibration: str
    driving_conditions: str
    summary: str
    status: str
    category: str
    created_at: datetime

    model_config = {"from_attributes": True}


class StatusUpdate(BaseModel):
    status: str
    summary: str | None = None


class RatingIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=1000)


class RatingOut(BaseModel):
    id: int
    request_id: int
    customer_id: int
    rating: int
    comment: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentOut(BaseModel):
    id: int
    title: str
    make: str
    model: str
    year: int | None
    document_type: str
    chunk_count: int

    model_config = {"from_attributes": True}


class QueryIn(BaseModel):
    question: str
    make: str | None = None
    model: str | None = None
    year: int | None = None
    top_k: int | None = None


class Citation(BaseModel):
    index: int
    document_id: int
    title: str
    section: str = ""
    snippet: str


class QueryOut(BaseModel):
    answer: str
    citations: list[Citation]
    retrieved: int
    abstained: bool = False
    mode: str = "vector"


class HybridQueryIn(QueryIn):
    use_rerank: bool = False


class SafetyAssessmentOut(BaseModel):
    id: int
    request_id: int
    severity: str
    matched_rules: list[str]
    escalation_status: str
    customer_message: str

    model_config = {"from_attributes": True}


class EscalationResolve(BaseModel):
    resolution: str
    customer_message: str = ""


class ProposalIn(BaseModel):
    request_id: int | None = None
    concern: str | None = None
    vehicle_id: int | None = None
    make: str | None = None
    model: str | None = None
    year: int | None = None


class AvailabilityIn(BaseModel):
    date: str
    branch_id: int = 1
    service_type: str = "general"
    duration_minutes: int = 60


class AppointmentIn(BaseModel):
    request_id: int | None = None
    vehicle_id: int | None = None
    branch_id: int = 1
    service_type: str = "general"
    starts_at: datetime
    duration_minutes: int = 60

    @field_validator("starts_at")
    @classmethod
    def _ensure_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class AppointmentOut(BaseModel):
    id: int
    request_id: int | None
    branch_id: int
    technician_id: int | None
    bay_id: int | None
    vehicle_id: int | None
    service_type: str
    starts_at: datetime
    duration_minutes: int
    status: str

    model_config = {"from_attributes": True}


class PartOut(BaseModel):
    id: int
    part_number: str
    name: str
    compatible_models: list[str]
    stock_qty: int
    reorder_level: int

    model_config = {"from_attributes": True}


class StockAdjustIn(BaseModel):
    delta: int
    reason: str = ""


class EvaluationOut(BaseModel):
    id: int
    kind: str
    score: float
    results: list[dict]
    created_at: datetime

    model_config = {"from_attributes": True}
