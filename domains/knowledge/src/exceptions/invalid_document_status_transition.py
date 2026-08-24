"""InvalidDocumentStatusTransitionError."""

from __future__ import annotations

from .knowledge_exceptions import KnowledgeDomainError


class InvalidDocumentStatusTransitionError(KnowledgeDomainError):
    """Raised when a Document's status transition method is called from a
    status it cannot validly move from — e.g. `mark_ready()` called on a
    Document that is still `PENDING` (never entered `PROCESSING`).

    Same state-machine discipline `InvalidIdentityStateError` already
    enforces for Identity's PENDING_VERIFICATION/ACTIVE/LOCKED/DEACTIVATED
    lifecycle — a bug in the Celery task driving this transition (Batch 04)
    should fail loudly here, not silently corrupt `Document.status`.
    """
