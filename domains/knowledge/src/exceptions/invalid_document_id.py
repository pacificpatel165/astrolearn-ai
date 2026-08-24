"""InvalidDocumentIdError."""

from __future__ import annotations

from .knowledge_exceptions import KnowledgeDomainError


class InvalidDocumentIdError(KnowledgeDomainError):
    """Raised when a DocumentId is constructed from an invalid UUID string."""
