"""Servicialo protocol v0.7 data models.

Pydantic v2 models for the two core entities (Service, Service Order),
the 8 dimensions, 9 universal states, and all supporting types.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ServiceVisibility(StrEnum):
    """Discovery level for services and orders."""
    PUBLIC = "public"
    UNLISTED = "unlisted"
    PRIVATE = "private"


class ServiceStatus(StrEnum):
    """The 9 universal lifecycle states plus exception states."""
    # Happy path (9 universal)
    REQUESTED = "requested"
    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    DOCUMENTED = "documented"
    INVOICED = "invoiced"
    COLLECTED = "collected"
    VERIFIED = "verified"
    # Exception states
    CANCELLED = "cancelled"
    DISPUTED = "disputed"
    REASSIGNING = "reassigning"
    RESCHEDULING = "rescheduling"
    PARTIAL = "partial"


class ServiceDimension(StrEnum):
    """The 8 dimensions that describe any professional service."""
    IDENTITY = "identity"
    PROVIDER = "provider"
    CLIENT = "client"
    SCHEDULE = "schedule"
    LOCATION = "location"
    LIFECYCLE = "lifecycle"
    PROOF = "proof"
    BILLING = "billing"


class BillingStatus(StrEnum):
    """Billing status, independent from lifecycle state."""
    PENDING = "pending"
    CHARGED = "charged"
    INVOICED = "invoiced"
    PAID = "paid"
    DISPUTED = "disputed"


class EvidenceType(StrEnum):
    """Types of delivery evidence."""
    GPS = "gps"
    SIGNATURE = "signature"
    PHOTO = "photo"
    DOCUMENT = "document"
    DURATION = "duration"
    NOTES = "notes"


class ExceptionType(StrEnum):
    """Exception flow types."""
    NO_SHOW = "no_show"
    CANCELLATION = "cancellation"
    DISPUTE = "dispute"
    RESCHEDULE = "reschedule"
    PARTIAL = "partial"


class TransitionMethod(StrEnum):
    """How a state transition was triggered."""
    AUTO = "auto"
    MANUAL = "manual"
    AGENT = "agent"


class ActorType(StrEnum):
    """Who performs an action."""
    CLIENT = "client"
    PROVIDER = "provider"
    ORGANIZATION = "organization"
    AGENT = "agent"


class LocationType(StrEnum):
    """Service delivery modality."""
    IN_PERSON = "in_person"
    VIRTUAL = "virtual"
    HOME_VISIT = "home_visit"


class ResourceType(StrEnum):
    """Physical resource categories."""
    ROOM = "room"
    BOX = "box"
    CHAIR = "chair"
    EQUIPMENT = "equipment"


class PaymentMethod(StrEnum):
    """Payment methods."""
    EFECTIVO = "efectivo"
    TRANSFERENCIA = "transferencia"
    MERCADOPAGO = "mercadopago"
    TARJETA = "tarjeta"


class ServiceOrderStatus(StrEnum):
    """Service Order lifecycle states."""
    DRAFT = "draft"
    PROPOSED = "proposed"
    NEGOTIATING = "negotiating"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TermType(StrEnum):
    """Service Order duration types."""
    PERMANENT = "permanent"
    ANNUAL = "annual"
    MONTHLY = "monthly"
    PER_MILESTONE = "per_milestone"
    PER_EVENT = "per_event"


class PricingModel(StrEnum):
    """How value is calculated in a Service Order."""
    FIXED = "fixed"
    TIME_AND_MATERIALS = "t&m"
    RATE_CARD = "rate_card"
    MIXED = "mixed"


class PaymentScheduleType(StrEnum):
    """When money moves."""
    UPFRONT = "upfront"
    MILESTONE = "milestone"
    PERIODIC = "periodic"
    ON_DELIVERY = "on_delivery"
    CUSTOM = "custom"


# ---------------------------------------------------------------------------
# Shared sub-models
# ---------------------------------------------------------------------------

class Coordinates(BaseModel):
    """Geographic coordinates."""
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class ActorRef(BaseModel):
    """Reference to who performs an action."""
    type: ActorType
    id: str
    on_behalf_of: ActorRef | None = None


class Transition(BaseModel):
    """A state change in the lifecycle."""
    from_state: str | None = Field(None, alias="from")
    to: str
    at: datetime
    by: str
    method: TransitionMethod | None = None
    metadata: dict[str, Any] | None = None

    model_config = {"populate_by_name": True}


class Exception_(BaseModel):
    """An exception event in the service lifecycle."""
    type: ExceptionType
    at: datetime
    initiated_by: str
    resolution: str | None = None
    resolved_at: datetime | None = None


class Evidence(BaseModel):
    """A piece of delivery evidence."""
    type: EvidenceType
    captured_at: datetime
    data: dict[str, Any]


# ---------------------------------------------------------------------------
# Dimension 2 — Provider
# ---------------------------------------------------------------------------

class Provider(BaseModel):
    """Who delivers the service."""
    id: str
    organization_id: str
    credentials: list[str] | None = None
    trust_score: float | None = Field(None, ge=0, le=100)


# ---------------------------------------------------------------------------
# Dimension 3 — Client
# ---------------------------------------------------------------------------

class Client(BaseModel):
    """Who receives the service."""
    id: str
    payer_id: str | None = None


# ---------------------------------------------------------------------------
# Dimension 4 — Schedule
# ---------------------------------------------------------------------------

class Schedule(BaseModel):
    """When the service occurs."""
    requested_at: datetime
    scheduled_for: datetime | None = None
    duration_expected: int | None = Field(None, ge=1)


# ---------------------------------------------------------------------------
# Dimension 5 — Location
# ---------------------------------------------------------------------------

class Location(BaseModel):
    """Where the service is delivered."""
    type: LocationType | None = None
    address: str | None = None
    room: str | None = None
    resource_id: str | None = None
    coordinates: Coordinates | None = None


# ---------------------------------------------------------------------------
# Dimension 5b — Resource
# ---------------------------------------------------------------------------

class Resource(BaseModel):
    """A physical entity required for service delivery."""
    id: str
    organization_id: str
    name: str
    type: ResourceType | None = None
    capacity: int = 1
    buffer_minutes: int = 0
    equipment: list[str] | None = None
    location: str | None = None
    is_active: bool = True
    rules: dict[str, Any] | None = None


class ResourceAvailability(BaseModel):
    """Recurring availability block for a Resource."""
    resource_id: str
    day_of_week: int = Field(ge=0, le=6)
    start_time: str
    end_time: str
    block_order: int | None = None
    is_available: bool = True
    timezone: str = "America/Santiago"


# ---------------------------------------------------------------------------
# Dimension 6 — Lifecycle
# ---------------------------------------------------------------------------

class Lifecycle(BaseModel):
    """Current position in the 9 universal states."""
    current_state: ServiceStatus
    transitions: list[Transition] | None = None
    exceptions: list[Exception_] | None = None


# ---------------------------------------------------------------------------
# Dimension 7 — Proof of Delivery
# ---------------------------------------------------------------------------

class Proof(BaseModel):
    """Proof of delivery."""
    checkin: datetime | None = None
    checkout: datetime | None = None
    duration_actual: int | None = Field(None, ge=0)
    evidence: list[Evidence] | None = None


# ---------------------------------------------------------------------------
# Dimension 8 — Billing
# ---------------------------------------------------------------------------

class Money(BaseModel):
    """Monetary amount with currency."""
    value: float = Field(ge=0)
    currency: str = Field(pattern=r"^[A-Z]{3}$")


class Billing(BaseModel):
    """Financial settlement for a service."""
    amount: Money
    payer: str | None = None
    status: BillingStatus | None = None
    charged_at: datetime | None = None
    payment_id: str | None = None
    tax_document: str | None = None


# ---------------------------------------------------------------------------
# Core Entity: Service (atomic unit)
# ---------------------------------------------------------------------------

class ServiceManifest(BaseModel):
    """Atomic unit of professional service delivery.

    Modeled across the 8 dimensions defined in the Servicialo protocol v0.7.
    """
    id: str
    service_order_id: str | None = None
    type: str
    vertical: str
    name: str
    duration_minutes: int = Field(ge=1)
    requirements: list[str] | None = None
    visibility: ServiceVisibility = ServiceVisibility.PUBLIC

    # Dimensions
    provider: Provider
    client: Client
    schedule: Schedule
    location: Location | None = None
    lifecycle: Lifecycle
    proof: Proof | None = None
    billing: Billing


# ---------------------------------------------------------------------------
# Service Order sub-models
# ---------------------------------------------------------------------------

class Scope(BaseModel):
    """What services are authorized under an order."""
    description: str
    service_types: list[str] = Field(min_length=1)
    quantity_limit: int | None = None
    hours_limit: float | None = None
    expiry_condition: str | None = None


class Term(BaseModel):
    """Duration and renewal terms."""
    type: TermType
    starts_at: datetime
    ends_at: datetime | None = None
    auto_renews: bool = False
    renewal_notice_days: int | None = None


class RateCardEntry(BaseModel):
    """Rate card entry by professional level."""
    level: str
    billable_rate: float = Field(ge=0)
    cost_rate: float | None = Field(None, ge=0)


class Pricing(BaseModel):
    """How value is calculated."""
    model: PricingModel
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    fixed_amount: float | None = Field(None, ge=0)
    rate_card: list[RateCardEntry] | None = None


class Installment(BaseModel):
    """A payment installment."""
    trigger: str
    amount: float | None = Field(None, ge=0)
    percentage: float | None = Field(None, ge=0, le=100)
    due_days: int | None = Field(None, ge=0)


class PaymentSchedule(BaseModel):
    """When money moves."""
    type: PaymentScheduleType
    installments: list[Installment] | None = None


class Ledger(BaseModel):
    """Computed from verified Services. Read-only."""
    services_verified: int = Field(0, ge=0)
    hours_consumed: float = Field(0, ge=0)
    amount_consumed: float = Field(0, ge=0)
    amount_billed: float = Field(0, ge=0)
    amount_collected: float = Field(0, ge=0)
    amount_remaining: float = Field(0, ge=0)


class ServiceOrderLifecycle(BaseModel):
    """Service Order lifecycle."""
    current_state: ServiceOrderStatus
    transitions: list[Transition] | None = None


# ---------------------------------------------------------------------------
# Core Entity: Service Order
# ---------------------------------------------------------------------------

class ServiceOrder(BaseModel):
    """A bilateral commercial agreement grouping one or more Services.

    Defined by scope, pricing, and payment schedule.
    """
    id: str
    organization_id: str
    client_id: str
    payer_id: str
    visibility: ServiceVisibility = ServiceVisibility.PRIVATE

    scope: Scope
    term: Term
    pricing: Pricing
    payment_schedule: PaymentSchedule
    ledger: Ledger | None = None
    lifecycle: ServiceOrderLifecycle
    service_ids: list[str] | None = None
