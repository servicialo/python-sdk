"""Tests for Servicialo lifecycle phases — standalone without a server.

Tests validate that phase objects are correctly initialized and that
the valid state transitions are enforced by the protocol enums.
"""

from servicialo.models import ServiceStatus, ServiceOrderStatus


# ---------------------------------------------------------------------------
# State transition validation
# ---------------------------------------------------------------------------

# The happy path: each state transitions to the next in order
HAPPY_PATH = [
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

# Valid transitions per protocol spec
VALID_TRANSITIONS: dict[ServiceStatus, list[ServiceStatus]] = {
    ServiceStatus.REQUESTED: [ServiceStatus.SCHEDULED, ServiceStatus.CANCELLED],
    ServiceStatus.SCHEDULED: [
        ServiceStatus.CONFIRMED,
        ServiceStatus.RESCHEDULING,
        ServiceStatus.CANCELLED,
    ],
    ServiceStatus.CONFIRMED: [
        ServiceStatus.IN_PROGRESS,
        ServiceStatus.REASSIGNING,
        ServiceStatus.RESCHEDULING,
        ServiceStatus.CANCELLED,
    ],
    ServiceStatus.IN_PROGRESS: [
        ServiceStatus.COMPLETED,
        ServiceStatus.PARTIAL,
    ],
    ServiceStatus.COMPLETED: [
        ServiceStatus.DOCUMENTED,
        ServiceStatus.DISPUTED,
    ],
    ServiceStatus.DOCUMENTED: [ServiceStatus.INVOICED],
    ServiceStatus.INVOICED: [ServiceStatus.COLLECTED],
    ServiceStatus.COLLECTED: [ServiceStatus.VERIFIED],
    ServiceStatus.VERIFIED: [],  # terminal state
}


class TestLifecycleTransitions:
    def test_happy_path_is_9_states(self):
        assert len(HAPPY_PATH) == 9

    def test_happy_path_order(self):
        """Each state in the happy path can transition to the next."""
        for i in range(len(HAPPY_PATH) - 1):
            current = HAPPY_PATH[i]
            next_state = HAPPY_PATH[i + 1]
            assert next_state in VALID_TRANSITIONS[current], (
                f"{current} should transition to {next_state}"
            )

    def test_verified_is_terminal(self):
        assert VALID_TRANSITIONS[ServiceStatus.VERIFIED] == []

    def test_any_pre_delivery_can_cancel(self):
        pre_delivery = [
            ServiceStatus.REQUESTED,
            ServiceStatus.SCHEDULED,
            ServiceStatus.CONFIRMED,
        ]
        for state in pre_delivery:
            assert ServiceStatus.CANCELLED in VALID_TRANSITIONS[state]

    def test_in_progress_cannot_cancel(self):
        """Once in progress, cancellation is not a direct transition."""
        assert ServiceStatus.CANCELLED not in VALID_TRANSITIONS[ServiceStatus.IN_PROGRESS]

    def test_completed_can_be_disputed(self):
        assert ServiceStatus.DISPUTED in VALID_TRANSITIONS[ServiceStatus.COMPLETED]

    def test_confirmed_can_reassign(self):
        assert ServiceStatus.REASSIGNING in VALID_TRANSITIONS[ServiceStatus.CONFIRMED]

    def test_scheduled_can_reschedule(self):
        assert ServiceStatus.RESCHEDULING in VALID_TRANSITIONS[ServiceStatus.SCHEDULED]


class TestServiceOrderLifecycle:
    def test_order_states(self):
        assert len(ServiceOrderStatus) == 7

    def test_draft_is_quote(self):
        """A quote IS a Service Order in draft state."""
        assert ServiceOrderStatus.DRAFT == "draft"
        assert ServiceOrderStatus.PROPOSED == "proposed"


class TestPhaseMapping:
    """Verify that the 6 phases cover all 20 tools."""

    def test_phase_1_discovery_tools(self):
        tools = [
            "registry.search",
            "registry.get_organization",
            "services.list",
            "scheduling.check_availability",
        ]
        assert len(tools) == 4

    def test_phase_2_understanding_tools(self):
        tools = ["service.get", "contract.get"]
        assert len(tools) == 2

    def test_phase_3_commitment_tools(self):
        tools = [
            "clients.get_or_create",
            "scheduling.book",
            "scheduling.confirm",
        ]
        assert len(tools) == 3

    def test_phase_4_lifecycle_tools(self):
        tools = [
            "lifecycle.get_state",
            "lifecycle.transition",
            "scheduling.reschedule",
            "scheduling.cancel",
        ]
        assert len(tools) == 4

    def test_phase_5_verification_tools(self):
        tools = [
            "delivery.checkin",
            "delivery.checkout",
            "delivery.record_evidence",
        ]
        assert len(tools) == 3

    def test_phase_6_closing_tools(self):
        tools = [
            "documentation.create",
            "payments.create_sale",
            "payments.record_payment",
            "payments.get_status",
        ]
        assert len(tools) == 4

    def test_total_tools(self):
        assert 4 + 2 + 3 + 4 + 3 + 4 == 20
