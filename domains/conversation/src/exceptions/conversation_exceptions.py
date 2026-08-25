"""Conversation Domain Exceptions — base error.

One base (`ConversationDomainError`), same shape as Knowledge's
`KnowledgeDomainError` — a single class every Conversation exception
inherits from, so callers can catch broadly or narrowly.
"""

from __future__ import annotations


class ConversationDomainError(Exception):
    """Base exception for all Conversation Domain errors.

    Every Conversation exception raised so far is a value-object
    validation failure, the `Message` role/answer_source invariant, or
    (Batch 07) `ConversationNotFoundError` — AskQuestion's own
    lookup-by-id failure, once a caller-supplied `conversation_id`
    stopped being purely hypothetical.
    """
