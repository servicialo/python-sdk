"""Tests for Servicialo models — standalone validation without a server."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from servicialo.models import (
    ActorRef,
    ActorType,
    Billing,
    BillingStatus,
    Client,
    Coordinates,
    Evidence,
    EvidenceType,
    Exception_,
    ExceptionType,
    Installment,
    Ledger,
    Lifecycle,
    Location,
    LocationType,
    Money,
    PaymentMethod,
    PaymentSchedule,
    PaymentScheduleType,
    Pricing,
    PricingModel,
    Proof,
    Provider,
    RateCardEntry,
    Resource,
    ResourceAvailability,
    ResourceType,
    Schedule,
    Scope,
    ServiceDimension,
    ServiceManifest,
    ServiceOrder,
    ServiceOrderLifecycle,
    ServiceOrderStatus,
    ServiceStatus,
    ServiceVisibility,
    Term,
    TermType,
    Transition,
    TransitionMethod,
)


# ---------------------------------------------------------------------------
# Enum tests
# ---------------------------------------------------------------------------

class TestEnums:
    def test_service_visibility_values(self):
        assert ServiceVisibility.PUBLIC == "public"
        assert ServiceVisibility.UNLISTED == "unlisted"
        assert ServiceVisibility.PRIVATE == "private"

    def test_service_status_happy_path(self):
        happy = [
            ServiceStatus.REQUESTED,
            ServiceStatus.SCHEDULED,
            ServiceStatus.CONFIRMED,
            ServiceStatus.IN_PROGRESS,
            ServiceStatus.COMPLETED,
            ServiceStatus.DOCUMENTED,
            ServiceStatus.INVOICED,
            ServiceStatus.COLLECTED,
            ServiceStatus.VERIFIED,
        ]
        assert len(happy) == 9

    def test_service_status_exceptions(self):
        exceptions = [
            ServiceStatus.CANCELLED,
            ServiceStatus.DISPUTED,
            ServiceStatus.REASSIGNING,
            ServiceStatus.RESCHEDULING,
            ServiceStatus.PARTIAL,
        ]
        assert len(exceptions) == 5
        assert len(ServiceStatus) == 14  # 9 + 5

    def test_service_dimension_count(self):
        assert len(ServiceDimension) == 8

    def test_billing_status(self):
        assert BillingStatus.CHARGED == "charged"
        assert BillingStatus.PAID == "paid"

    def test_evidence_types(self):
        assert len(EvidenceType) == 6

    def test_payment_methods(self):
        assert PaymentMethod.EFECTIVO == "efectivo"
        assert PaymentMethod.TARJETA == "tarjeta"

    def test_service_order_status(self):
        assert len(ServiceOrderStatus) == 7
        assert ServiceOrderStatus.DRAFT == "draft"

    def test_pricing_model_tam(self):
        assert PricingModel.TIME_AND_MATERIALS == "t&m"


# ---------------------------------------------------------------------------
# Sub-model tests
# ---------------------------------------------------------------------------

class TestSubModels:
    def test_coordinates(self):
        c = Coordinates(lat=-33.42, lng=-70.61)
        assert c.lat == -33.42
        assert c.lng == -70.61

    def test_coordinates_validation(self):
        with pytest.raises(ValidationError):
            Coordinates(lat=91, lng=0)
        with pytest.raises(ValidationError):
            Coordinates(lat=0, lng=181)

    def test_actor_ref(self):
        actor = ActorRef(type=ActorType.AGENT, id="agent_001")
        assert actor.type == "agent"
        d = actor.model_dump(by_alias=True)
        assert d["type"] == "agent"

    def test_actor_ref_delegation(self):
        actor = ActorRef(
            type=ActorType.AGENT,
            id="agent_001",
            on_behalf_of=ActorRef(type=ActorType.CLIENT, id="cli_123"),
        )
        assert actor.on_behalf_of is not None
        assert actor.on_behalf_of.type == ActorType.CLIENT

    def test_transition(self):
        t = Transition(
            **{"from": "requested", "to": "scheduled"},
            at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            by="system",
            method=TransitionMethod.AUTO,
        )
        assert t.from_state == "requested"
        assert t.to == "scheduled"

    def test_exception(self):
        e = Exception_(
            type=ExceptionType.NO_SHOW,
            at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            initiated_by="system",
        )
        assert e.type == "no_show"

    def test_evidence(self):
        ev = Evidence(
            type=EvidenceType.GPS,
            captured_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            data={"lat": -33.42, "lng": -70.61},
        )
        assert ev.type == "gps"

    def test_money(self):
        m = Money(value=35000, currency="CLP")
        assert m.value == 35000

    def test_money_invalid_currency(self):
        with pytest.raises(ValidationError):
            Money(value=100, currency="clp")  # must be uppercase

    def test_resource(self):
        r = Resource(
            id="res_box3",
            organization_id="org_1",
            name="Box 3",
            type=ResourceType.BOX,
            capacity=1,
            buffer_minutes=15,
        )
        assert r.buffer_minutes == 15
        assert r.is_active is True

    def test_resource_availability(self):
        ra = ResourceAvailability(
            resource_id="res_box3",
            day_of_week=1,
            start_time="08:00",
            end_time="18:00",
        )
        assert ra.timezone == "America/Santiago"


# ---------------------------------------------------------------------------
# ServiceManifest tests
# ---------------------------------------------------------------------------

class TestServiceManifest:
    @pytest.fixture
    def manifest_data(self):
        now = datetime(2026, 2, 10, 8, 0, 0, tzinfo=timezone.utc)
        return {
            "id": "svc_abc123",
            "type": "physical_therapy_session",
            "vertical": "health",
            "name": "Kinesiology Session - 45min",
            "duration_minutes": 45,
            "requirements": ["medical_referral"],
            "visibility": "public",
            "provider": {
                "id": "prov_xyz789",
                "organization_id": "org_mamapro",
                "credentials": ["kinesiologist_cl"],
                "trust_score": 92,
            },
            "client": {"id": "cli_def456", "payer_id": "payer_fonasa"},
            "schedule": {
                "requested_at": now.isoformat(),
                "scheduled_for": now.replace(hour=10).isoformat(),
                "duration_expected": 45,
            },
            "location": {
                "type": "in_person",
                "address": "Av. Providencia 1234, Santiago",
                "room": "Box 3",
                "coordinates": {"lat": -33.42, "lng": -70.61},
            },
            "lifecycle": {"current_state": "requested"},
            "billing": {
                "amount": {"value": 35000, "currency": "CLP"},
                "payer": "payer_fonasa",
                "status": "pending",
            },
        }

    def test_full_manifest(self, manifest_data):
        svc = ServiceManifest(**manifest_data)
        assert svc.id == "svc_abc123"
        assert svc.visibility == ServiceVisibility.PUBLIC
        assert svc.provider.trust_score == 92
        assert svc.client.payer_id == "payer_fonasa"
        assert svc.lifecycle.current_state == ServiceStatus.REQUESTED
        assert svc.billing.amount.value == 35000
        assert svc.billing.amount.currency == "CLP"

    def test_default_visibility(self, manifest_data):
        del manifest_data["visibility"]
        svc = ServiceManifest(**manifest_data)
        assert svc.visibility == ServiceVisibility.PUBLIC

    def test_invalid_duration(self, manifest_data):
        manifest_data["duration_minutes"] = 0
        with pytest.raises(ValidationError):
            ServiceManifest(**manifest_data)

    def test_serialization_roundtrip(self, manifest_data):
        svc = ServiceManifest(**manifest_data)
        d = svc.model_dump()
        svc2 = ServiceManifest(**d)
        assert svc2.id == svc.id
        assert svc2.billing.amount.value == svc.billing.amount.value


# ---------------------------------------------------------------------------
# ServiceOrder tests
# ---------------------------------------------------------------------------

class TestServiceOrder:
    @pytest.fixture
    def order_data(self):
        now = datetime(2026, 2, 1, tzinfo=timezone.utc)
        return {
            "id": "so_abc123",
            "organization_id": "org_1",
            "client_id": "cli_1",
            "payer_id": "payer_isapre",
            "scope": {
                "description": "12 sesiones de kinesiología deportiva",
                "service_types": ["physical_therapy_session"],
                "quantity_limit": 12,
            },
            "term": {
                "type": "per_event",
                "starts_at": now.isoformat(),
            },
            "pricing": {
                "model": "fixed",
                "currency": "CLP",
                "fixed_amount": 420000,
            },
            "payment_schedule": {"type": "upfront"},
            "lifecycle": {"current_state": "draft"},
        }

    def test_full_order(self, order_data):
        order = ServiceOrder(**order_data)
        assert order.id == "so_abc123"
        assert order.visibility == ServiceVisibility.PRIVATE
        assert order.scope.quantity_limit == 12
        assert order.pricing.model == PricingModel.FIXED
        assert order.lifecycle.current_state == ServiceOrderStatus.DRAFT

    def test_default_visibility_private(self, order_data):
        order = ServiceOrder(**order_data)
        assert order.visibility == ServiceVisibility.PRIVATE

    def test_rate_card_pricing(self, order_data):
        order_data["pricing"] = {
            "model": "rate_card",
            "currency": "USD",
            "rate_card": [
                {"level": "junior", "billable_rate": 150, "cost_rate": 80},
                {"level": "senior", "billable_rate": 250, "cost_rate": 120},
            ],
        }
        order = ServiceOrder(**order_data)
        assert len(order.pricing.rate_card) == 2
        assert order.pricing.rate_card[0].level == "junior"

    def test_milestone_payments(self, order_data):
        order_data["payment_schedule"] = {
            "type": "milestone",
            "installments": [
                {"trigger": "contract_signed", "percentage": 30, "due_days": 0},
                {"trigger": "milestone_1_approved", "percentage": 40, "due_days": 15},
                {"trigger": "milestone_2_approved", "percentage": 30, "due_days": 15},
            ],
        }
        order = ServiceOrder(**order_data)
        assert len(order.payment_schedule.installments) == 3

    def test_ledger(self, order_data):
        order_data["ledger"] = {
            "services_verified": 4,
            "hours_consumed": 3.0,
            "amount_consumed": 140000,
            "amount_billed": 420000,
            "amount_collected": 420000,
            "amount_remaining": 280000,
        }
        order = ServiceOrder(**order_data)
        assert order.ledger.services_verified == 4
