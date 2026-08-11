"""InvalidFactIdError."""

from __future__ import annotations

from .knowledge_exceptions import KnowledgeDomainError


class InvalidFactIdError(KnowledgeDomainError):
    """Raised when a FactId is constructed from an invalid UUID string."""
