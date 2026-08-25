"""Conversation Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.conversation.src.aggregates.conversation import Conversation
from domains.conversation.src.value_objects.conversation_id import ConversationId


@runtime_checkable
class ConversationRepository(Protocol):
    """Port for persisting and retrieving Conversation aggregates.

    Two operations — the minimum this batch's domain layer needs:
    `save` (a new Conversation; nothing about Conversation itself
    changes after creation in this slice, so `save` only ever inserts
    in practice, same as `FactRepository`'s own `save`) and
    `find_by_id` (the deferred AskQuestion use case needs to load an
    existing Conversation when the caller passes a `conversation_id`).
    No `find_by_learner_id`/`list_all`/etc. yet — same "add it when
    something asks for it" discipline every other port in this codebase
    follows.
    """

    def save(self, conversation: Conversation) -> None:
        """Persist a Conversation — a new chat session."""
        ...

    def find_by_id(self, conversation_id: ConversationId) -> Conversation | None:
        """Return the Conversation with the given id, or None if it
        doesn't exist."""
        ...
