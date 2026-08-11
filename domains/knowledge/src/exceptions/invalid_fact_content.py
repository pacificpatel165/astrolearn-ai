"""InvalidFactContentError."""

from __future__ import annotations

from .knowledge_exceptions import KnowledgeDomainError


class InvalidFactContentError(KnowledgeDomainError):
    """Raised when a Fact's content fails basic structural validation
    (empty, or over the length cap) — see FactContent's own docstring.
    """
