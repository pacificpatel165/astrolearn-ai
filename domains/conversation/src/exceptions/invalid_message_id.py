"""InvalidMessageIdError."""

from __future__ import annotations

from .conversation_exceptions import ConversationDomainError


class InvalidMessageIdError(ConversationDomainError):
    """Raised when a MessageId is constructed from an invalid UUID
    string."""
