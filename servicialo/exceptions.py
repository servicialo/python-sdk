"""Servicialo SDK exceptions organized by protocol phase."""

from __future__ import annotations


class ServicialoError(Exception):
    """Base exception for all Servicialo SDK errors."""

    def __init__(self, message: str, *, status_code: int | None = None, body: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.body = body


# ---------------------------------------------------------------------------
# Phase 1: Discovery
# ---------------------------------------------------------------------------

class DiscoveryError(ServicialoError):
    """Error during service discovery (registry search, org lookup, availability)."""


class OrganizationNotFoundError(DiscoveryError):
    """Organization slug not found in registry."""


class ServiceNotFoundError(DiscoveryError):
    """Service ID not found."""


# ---------------------------------------------------------------------------
# Phase 2: Understanding
# ---------------------------------------------------------------------------

class UnderstandingError(ServicialoError):
    """Error during service understanding (get service, get contract)."""


class ContractNotFoundError(UnderstandingError):
    """No contract found for this service/org combination."""


# ---------------------------------------------------------------------------
# Phase 3: Commitment
# ---------------------------------------------------------------------------

class CommitmentError(ServicialoError):
    """Error during commitment (client resolution, booking, confirmation)."""


class ClientResolutionError(CommitmentError):
    """Could not find or create client."""


class BookingConflictError(CommitmentError):
    """Time slot unavailable — provider, client, or resource conflict."""


class ConfirmationError(CommitmentError):
    """Session could not be confirmed."""


# ---------------------------------------------------------------------------
# Phase 4: Lifecycle
# ---------------------------------------------------------------------------

class LifecycleError(ServicialoError):
    """Error during lifecycle management."""


class InvalidTransitionError(LifecycleError):
    """State transition is not valid from current state."""


class RescheduleError(LifecycleError):
    """Session could not be rescheduled."""


class CancellationError(LifecycleError):
    """Session could not be cancelled."""


# ---------------------------------------------------------------------------
# Phase 5: Verification
# ---------------------------------------------------------------------------

class VerificationError(ServicialoError):
    """Error during delivery verification (checkin, checkout, evidence)."""


class CheckinError(VerificationError):
    """Check-in failed."""


class CheckoutError(VerificationError):
    """Check-out failed."""


class EvidenceError(VerificationError):
    """Evidence recording failed."""


# ---------------------------------------------------------------------------
# Phase 6: Closing
# ---------------------------------------------------------------------------

class ClosingError(ServicialoError):
    """Error during closing (documentation, payment, settlement)."""


class DocumentationError(ClosingError):
    """Documentation creation failed."""


class PaymentError(ClosingError):
    """Payment creation or recording failed."""


# ---------------------------------------------------------------------------
# Auth / Transport
# ---------------------------------------------------------------------------

class AuthenticationError(ServicialoError):
    """Invalid or missing API key."""


class AuthorizationError(ServicialoError):
    """Insufficient permissions for this operation."""
