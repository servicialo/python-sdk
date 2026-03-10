"""Servicialo protocol lifecycle — 6 phases mapping to 20 MCP tools.

Each phase is a namespace class with async methods that mirror the
TypeScript MCP server tools. Methods accept typed parameters and return
parsed Pydantic models where applicable.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .models import (
    ActorRef,
    Coordinates,
    EvidenceType,
    PaymentMethod,
    ServiceStatus,
)

if TYPE_CHECKING:
    from .client import ServicialoClient


# ---------------------------------------------------------------------------
# Phase 1: Discovery — public, no auth required
# ---------------------------------------------------------------------------

class Discovery:
    """Phase 1: Discover organizations, services, and availability."""

    def __init__(self, client: ServicialoClient) -> None:
        self._c = client

    async def search_registry(
        self,
        vertical: str,
        *,
        location: str | None = None,
        country: str = "cl",
        limit: int = 10,
    ) -> dict[str, Any]:
        """Search Servicialo-compatible organizations."""
        params: dict[str, Any] = {"vertical": vertical, "country": country, "limit": limit}
        if location:
            params["location"] = location
        return await self._c._pub_get("/api/servicialo/registry", params=params)

    async def get_organization(
        self,
        org_slug: str,
        *,
        country: str = "cl",
    ) -> dict[str, Any]:
        """Get public details of an organization."""
        return await self._c._pub_get(
            f"/api/servicialo/{org_slug}/services",
            params={"country": country},
        )

    async def list_services(self, org_slug: str) -> list[dict[str, Any]]:
        """List the public service catalog of an organization."""
        return await self._c._pub_get(f"/api/servicialo/{org_slug}/services")

    async def check_availability(
        self,
        org_slug: str,
        *,
        date_from: str,
        date_to: str,
        service_id: str | None = None,
        provider_id: str | None = None,
        resource_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Check available time slots (3-variable: provider AND client AND resource)."""
        params: dict[str, Any] = {"from": date_from, "to": date_to}
        if service_id:
            params["serviceId"] = service_id
        if provider_id:
            params["providerId"] = provider_id
        if resource_id:
            params["resourceId"] = resource_id
        return await self._c._pub_get(f"/api/servicialo/{org_slug}/availability", params=params)


# ---------------------------------------------------------------------------
# Phase 2: Understanding — authenticated
# ---------------------------------------------------------------------------

class Understanding:
    """Phase 2: Understand the full 8-dimension service definition and contract."""

    def __init__(self, client: ServicialoClient) -> None:
        self._c = client

    async def get_service(self, service_id: str) -> dict[str, Any]:
        """Get complete 8-dimension service definition."""
        return await self._c._get(f"/coordinalo/services/{service_id}")

    async def get_contract(self, service_id: str, org_id: str) -> dict[str, Any]:
        """Get pre-agreed service contract (evidence requirements, policies)."""
        return await self._c._get(
            f"/coordinalo/services/{service_id}/contract",
            params={"orgId": org_id},
        )


# ---------------------------------------------------------------------------
# Phase 3: Commitment — authenticated
# ---------------------------------------------------------------------------

class Commitment:
    """Phase 3: Resolve client identity, book and confirm sessions."""

    def __init__(self, client: ServicialoClient) -> None:
        self._c = client

    async def get_or_create_client(
        self,
        actor: ActorRef,
        *,
        email: str | None = None,
        phone: str | None = None,
        name: str | None = None,
        last_name: str | None = None,
    ) -> dict[str, Any]:
        """Search for client by email/phone. Create if not found."""
        body: dict[str, Any] = {"actor": actor.model_dump(by_alias=True)}
        if email:
            body["email"] = email
        if phone:
            body["phone"] = phone
        if name:
            body["name"] = name
        if last_name:
            body["last_name"] = last_name
        return await self._c._post("/relacionalo/clients/upsert", body=body)

    async def book(
        self,
        *,
        service_id: str,
        provider_id: str,
        client_id: str,
        starts_at: str,
        actor: ActorRef,
        resource_id: str | None = None,
    ) -> dict[str, Any]:
        """Book a new session. Creates session in 'requested' state."""
        body: dict[str, Any] = {
            "serviceId": service_id,
            "providerId": provider_id,
            "clientId": client_id,
            "startTime": starts_at,
            "actor": actor.model_dump(by_alias=True),
        }
        if resource_id:
            body["resourceId"] = resource_id
        return await self._c._post("/coordinalo/sessions", body=body)

    async def confirm(self, session_id: str, actor: ActorRef) -> dict[str, Any]:
        """Confirm a booked session."""
        return await self._c._post(
            f"/coordinalo/sessions/{session_id}/confirm",
            body={"actor": actor.model_dump(by_alias=True)},
        )


# ---------------------------------------------------------------------------
# Phase 4: Lifecycle — authenticated
# ---------------------------------------------------------------------------

class LifecyclePhase:
    """Phase 4: Manage session lifecycle, reschedule, cancel."""

    def __init__(self, client: ServicialoClient) -> None:
        self._c = client

    async def get_state(self, session_id: str) -> dict[str, Any]:
        """Get current state, valid transitions, and transition history."""
        return await self._c._get(f"/coordinalo/sessions/{session_id}/lifecycle")

    async def transition(
        self,
        session_id: str,
        *,
        to_state: ServiceStatus,
        actor: ActorRef,
        reason: str | None = None,
        evidence: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute a state transition."""
        body: dict[str, Any] = {
            "toState": to_state.value,
            "actor": actor.model_dump(by_alias=True),
        }
        if reason:
            body["reason"] = reason
        if evidence:
            body["evidence"] = evidence
        return await self._c._post(
            f"/coordinalo/sessions/{session_id}/lifecycle/transition",
            body=body,
        )

    async def reschedule(
        self,
        session_id: str,
        *,
        new_datetime: str,
        actor: ActorRef,
    ) -> dict[str, Any]:
        """Move session to a new date/time."""
        return await self._c._put(
            f"/coordinalo/sessions/{session_id}",
            body={"startTime": new_datetime, "actor": actor.model_dump(by_alias=True)},
        )

    async def cancel(
        self,
        session_id: str,
        *,
        actor: ActorRef,
        reason: str | None = None,
    ) -> dict[str, Any]:
        """Cancel a session. Applies cancellation policy from contract."""
        body: dict[str, Any] = {"actor": actor.model_dump(by_alias=True)}
        if reason:
            body["reason"] = reason
        return await self._c._post(
            f"/coordinalo/sessions/{session_id}/cancel",
            body=body,
        )


# ---------------------------------------------------------------------------
# Phase 5: Verification — authenticated
# ---------------------------------------------------------------------------

class Verification:
    """Phase 5: Verify delivery with checkin, checkout, and evidence."""

    def __init__(self, client: ServicialoClient) -> None:
        self._c = client

    async def checkin(
        self,
        session_id: str,
        *,
        actor: ActorRef,
        location: Coordinates | None = None,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Register check-in. Moves session to 'in_progress'."""
        body: dict[str, Any] = {"actor": actor.model_dump(by_alias=True)}
        if location:
            body["location"] = location.model_dump()
        if timestamp:
            body["timestamp"] = timestamp
        return await self._c._post(
            f"/coordinalo/sessions/{session_id}/checkin",
            body=body,
        )

    async def checkout(
        self,
        session_id: str,
        *,
        actor: ActorRef,
        location: Coordinates | None = None,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Register check-out. Moves session to 'delivered'."""
        body: dict[str, Any] = {"actor": actor.model_dump(by_alias=True)}
        if location:
            body["location"] = location.model_dump()
        if timestamp:
            body["timestamp"] = timestamp
        return await self._c._post(
            f"/coordinalo/sessions/{session_id}/checkout",
            body=body,
        )

    async def record_evidence(
        self,
        session_id: str,
        *,
        evidence_type: EvidenceType,
        data: dict[str, Any],
        actor: ActorRef,
    ) -> dict[str, Any]:
        """Record delivery evidence per contract requirements."""
        return await self._c._post(
            f"/coordinalo/sessions/{session_id}/evidence",
            body={
                "evidenceType": evidence_type.value,
                "data": data,
                "actor": actor.model_dump(by_alias=True),
            },
        )


# ---------------------------------------------------------------------------
# Phase 6: Closing — authenticated
# ---------------------------------------------------------------------------

class Closing:
    """Phase 6: Documentation, billing, and payment settlement."""

    def __init__(self, client: ServicialoClient) -> None:
        self._c = client

    async def create_documentation(
        self,
        session_id: str,
        *,
        content: str,
        actor: ActorRef,
        template_id: str | None = None,
    ) -> dict[str, Any]:
        """Generate service documentation. Moves session to 'documented'."""
        body: dict[str, Any] = {
            "content": content,
            "actor": actor.model_dump(by_alias=True),
        }
        if template_id:
            body["templateId"] = template_id
        return await self._c._post(
            f"/coordinalo/sessions/{session_id}/documentation",
            body=body,
        )

    async def create_sale(
        self,
        *,
        client_id: str,
        service_id: str,
        provider_id: str,
        unit_price: float,
        quantity: int = 1,
    ) -> dict[str, Any]:
        """Create a sale (charge) for a documented service."""
        return await self._c._post(
            "/planificalo/sales",
            body={
                "clientId": client_id,
                "serviceId": service_id,
                "providerId": provider_id,
                "quantity": quantity,
                "unitPrice": unit_price,
            },
        )

    async def record_payment(
        self,
        *,
        venta_id: str,
        amount: float,
        method: PaymentMethod,
        reference: str | None = None,
    ) -> dict[str, Any]:
        """Record a payment received against a sale."""
        body: dict[str, Any] = {
            "ventaId": venta_id,
            "amount": amount,
            "paymentMethod": method.value,
        }
        if reference:
            body["reference"] = reference
        return await self._c._post("/planificalo/payments", body=body)

    async def get_payment_status(
        self,
        *,
        sale_id: str | None = None,
        client_id: str | None = None,
    ) -> dict[str, Any]:
        """Check payment status for a sale or full client account history."""
        if sale_id:
            return await self._c._get(f"/planificalo/sales/{sale_id}")
        if client_id:
            return await self._c._get(f"/planificalo/clients/{client_id}/account-history")
        msg = "Either sale_id or client_id is required"
        raise ValueError(msg)
