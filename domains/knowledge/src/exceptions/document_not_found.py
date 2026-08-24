"""DocumentNotFoundError."""

from __future__ import annotations

from .knowledge_exceptions import KnowledgeDomainError


class DocumentNotFoundError(KnowledgeDomainError):
    """Raised when ProcessDocument (Batch 04) is given a document_id
    that doesn't resolve to a real Document row.

    Not reachable through today's HTTP surface (nothing takes a
    document_id from a caller yet) — this is the Celery task's own
    failure mode if it's ever handed a stale/bad id, e.g. a message
    left over from a Document that was somehow deleted between enqueue
    and processing (no delete operation exists yet, but the check costs
    nothing to have ready — same reasoning `get_current_identity`'s own
    "identity no longer exists" check gives).
    """
