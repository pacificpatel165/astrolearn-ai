"""InvalidTopicError."""

from __future__ import annotations

from .knowledge_exceptions import KnowledgeDomainError


class InvalidTopicError(KnowledgeDomainError):
    """Raised when a Topic tag fails basic structural validation (empty,
    or over the length cap) — see Topic's own docstring.
    """
