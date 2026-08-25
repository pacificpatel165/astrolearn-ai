"""Message Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.conversation.src.aggregates.message import Message
from domains.conversation.src.value_objects.conversation_id import ConversationId


@runtime_checkable
class MessageRepository(Protocol):
    """Port for persisting and retrieving Message aggregates.

    `save`, not `save_many` — unlike Chunk (a whole Document's worth
    produced in one chunking pass), the deferred AskQuestion use case
    creates exactly two Messages per call (the learner's question, the
    assistant's answer), each with its own point in time and its own
    provenance, so a plain single-item `save` matches the real call
    shape. `find_by_conversation_id` is the "list independently" read
    ADR-012's own Rationale names as the reason `Message` is a
    normalized entity in the first place.
    """

    def save(self, message: Message) -> None:
        """Persist a Message — one turn within a Conversation."""
        ...

    def find_by_conversation_id(self, conversation_id: ConversationId) -> list[Message]:
        """Return every Message belonging to the given Conversation, in
        chronological order (by created_at)."""
        ...
