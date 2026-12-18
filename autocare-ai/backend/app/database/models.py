from datetime import datetime, timezone

from sqlmodel import JSON, Column, Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    __tablename__ = "users"
    id: int | None = Field(default=None, primary_key=True)
    name: str
    email: str = Field(index=True, unique=True)
    password_hash: str
    role: str = "customer"
    created_at: datetime = Field(default_factory=utcnow)


class Customer(SQLModel, table=True):
    __tablename__ = "customers"
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id")
    phone: str = ""
    address: str = ""


class Branch(SQLModel, table=True):
    __tablename__ = "branches"
    id: int | None = Field(default=None, primary_key=True)
    name: str
    address: str = ""


class Vehicle(SQLModel, table=True):
    __tablename__ = "vehicles"
    id: int | None = Field(default=None, primary_key=True)
    customer_id: int = Field(index=True, foreign_key="customers.id")
    make: str
    model: str
    year: int
    registration_no: str = ""
    odometer: int = 0
    created_at: datetime = Field(default_factory=utcnow)


class ServiceRequest(SQLModel, table=True):
    __tablename__ = "service_requests"
    id: int | None = Field(default=None, primary_key=True)
    vehicle_id: int = Field(index=True, foreign_key="vehicles.id")
    customer_id: int = Field(index=True, foreign_key="customers.id")
    description: str
    warning_lights: str = ""
    noises: str = ""
    odours: str = ""
    vibration: str = ""
    driving_conditions: str = ""
    summary: str = ""
    status: str = "submitted"
    category: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class SafetyAssessment(SQLModel, table=True):
    __tablename__ = "safety_assessments"
    id: int | None = Field(default=None, primary_key=True)
    request_id: int = Field(index=True, foreign_key="service_requests.id")
    severity: str = "none"
    matched_rules: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    escalation_status: str = "none"
    customer_message: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class Document(SQLModel, table=True):
    __tablename__ = "documents"
    id: int | None = Field(default=None, primary_key=True)
    title: str
    make: str = ""
    model: str = ""
    year: int | None = None
    document_type: str = "manual"
    storage_path: str = ""
    chunk_count: int = 0
    created_at: datetime = Field(default_factory=utcnow)


class DocumentChunk(SQLModel, table=True):
    __tablename__ = "document_chunks"
    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(index=True, foreign_key="documents.id")
    text: str
    make: str = ""
    model: str = ""
    year: int | None = None
    section: str = ""
    chunk_index: int = 0


class Technician(SQLModel, table=True):
    __tablename__ = "technicians"
    id: int | None = Field(default=None, primary_key=True)
    name: str
    skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    branch_id: int = Field(default=1, foreign_key="branches.id")
    active: bool = True


class ServiceBay(SQLModel, table=True):
    __tablename__ = "service_bays"
    id: int | None = Field(default=None, primary_key=True)
    branch_id: int = Field(default=1, foreign_key="branches.id")
    bay_type: str = "general"
    status: str = "available"


class Appointment(SQLModel, table=True):
    __tablename__ = "appointments"
    id: int | None = Field(default=None, primary_key=True)
    request_id: int | None = Field(default=None, foreign_key="service_requests.id")
    branch_id: int = Field(default=1, foreign_key="branches.id")
    technician_id: int | None = Field(default=None, foreign_key="technicians.id")
    bay_id: int | None = Field(default=None, foreign_key="service_bays.id")
    vehicle_id: int | None = Field(default=None, foreign_key="vehicles.id")
    service_type: str = "general"
    starts_at: datetime
    duration_minutes: int = 60
    status: str = "proposed"
    approved_by: int | None = None
    created_at: datetime = Field(default_factory=utcnow)


class Part(SQLModel, table=True):
    __tablename__ = "parts"
    id: int | None = Field(default=None, primary_key=True)
    part_number: str = Field(index=True, unique=True)
    name: str
    compatible_models: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    stock_qty: int = 0
    reorder_level: int = 3


class ServiceRating(SQLModel, table=True):
    __tablename__ = "service_ratings"
    id: int | None = Field(default=None, primary_key=True)
    request_id: int = Field(index=True, unique=True, foreign_key="service_requests.id")
    customer_id: int = Field(index=True, foreign_key="customers.id")
    rating: int = 0
    comment: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class ServiceRecord(SQLModel, table=True):
    __tablename__ = "service_records"
    id: int | None = Field(default=None, primary_key=True)
    vehicle_id: int = Field(index=True, foreign_key="vehicles.id")
    appointment_id: int | None = Field(default=None, foreign_key="appointments.id")
    work_summary: str
    completed_at: datetime = Field(default_factory=utcnow)


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"
    id: int | None = Field(default=None, primary_key=True)
    actor_id: int | None = None
    action: str
    entity_type: str = ""
    entity_id: int | None = None
    detail: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class EvaluationRun(SQLModel, table=True):
    __tablename__ = "evaluation_runs"
    id: int | None = Field(default=None, primary_key=True)
    kind: str
    results: list[dict] = Field(default_factory=list, sa_column=Column(JSON))
    score: float = 0.0
    created_at: datetime = Field(default_factory=utcnow)
