"""Conversation Domain Exceptions — base error.

One base (`ConversationDomainError`), same shape as Knowledge's
`KnowledgeDomainError` — a single class every Conversation exception
inherits from, so callers can catch broadly or narrowly.
"""

from __future__ import annotations


class ConversationDomainError(Exception):
    """Base exception for all Conversation Domain errors.

    Deliberately nothing more specific here yet — this first slice
    (persistence only, no orchestration use case) has no lookup-by-id
    failure or state transition to violate, only value-object
    validation and the role/answer_source invariant on `Message`, each
    of which raises its own narrower error below. A
    `ConversationNotFoundError` belongs here the day AskQuestion (the
    deferred orchestration batch) actually needs one.
    """
