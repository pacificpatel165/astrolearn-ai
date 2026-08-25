"""InvalidConversationIdError."""

from __future__ import annotations

from .conversation_exceptions import ConversationDomainError


class InvalidConversationIdError(ConversationDomainError):
    """Raised when a ConversationId is constructed from an invalid UUID
    string."""
