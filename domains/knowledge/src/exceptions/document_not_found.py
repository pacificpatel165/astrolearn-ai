"""DocumentNotFoundError."""

from __future__ import annotations

from .knowledge_exceptions import KnowledgeDomainError


class DocumentNotFoundError(KnowledgeDomainError):
    """Raised when a document_id doesn't resolve to a real Document row.

    Originally (Batch 04) this was the Celery ProcessDocument task's own
    failure mode for a stale/bad id — not reachable through HTTP at all,
    since nothing took a document_id from a caller. Batch 10b's `DELETE
    /documents/{document_id}` is the first endpoint that does, raised
    when an Admin gives an id with no matching Document (mapped to 404
    in `apps/api/errors.py`).
    """
