"""InvalidChunkContentError."""

from __future__ import annotations

from .knowledge_exceptions import KnowledgeDomainError


class InvalidChunkContentError(KnowledgeDomainError):
    """Raised when Chunk content fails basic structural validation (empty,
    or over the domain-level max-length safety net) — see ChunkContent's
    own docstring.
    """
