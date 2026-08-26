"""MessageNotFoundError."""

from __future__ import annotations

from .conversation_exceptions import ConversationDomainError


class MessageNotFoundError(ConversationDomainError):
    """Raised when PromoteMessageToFact (Batch 12) is given a message_id
    that doesn't resolve to a real Message.

    Same "fail loudly on a caller-supplied id that doesn't exist"
    reasoning `ConversationNotFoundError`'s own docstring gives — there
    is no silent fallback that would make sense here either.
    """
