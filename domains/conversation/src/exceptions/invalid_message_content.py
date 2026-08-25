"""InvalidMessageContentError."""

from __future__ import annotations

from .conversation_exceptions import ConversationDomainError


class InvalidMessageContentError(ConversationDomainError):
    """Raised when MessageContent is constructed from empty or
    over-length input."""
