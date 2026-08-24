"""InvalidChunkIdError."""

from __future__ import annotations

from .knowledge_exceptions import KnowledgeDomainError


class InvalidChunkIdError(KnowledgeDomainError):
    """Raised when a ChunkId is constructed from an invalid UUID string."""
