"""ConversationNotFoundError."""

from __future__ import annotations

from .conversation_exceptions import ConversationDomainError


class ConversationNotFoundError(ConversationDomainError):
    """Raised when AskQuestion (Batch 07) is given a conversation_id
    that doesn't resolve to a real Conversation row.

    Same reasoning `DocumentNotFoundError`'s own docstring gives: a
    caller-supplied id that no longer exists (or never did) should fail
    loudly here, not silently start a fresh Conversation under the hood
    — that would let a stale/mistyped id quietly lose the caller's
    conversation history instead of surfacing the mismatch.
    """
