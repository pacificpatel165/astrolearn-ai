"""In-memory fake implementing MessageRepository, for tests only.

Not a production adapter — same purpose InMemoryConversationRepository
serves.
"""

from __future__ import annotations

from domains.conversation.src.aggregates.message import Message
from domains.conversation.src.value_objects.conversation_id import ConversationId
from domains.conversation.src.value_objects.message_id import MessageId


class InMemoryMessageRepository:
    """Dictionary-backed stand-in for the MessageRepository port."""

    def __init__(self) -> None:
        self._messages: dict[MessageId, Message] = {}

    def save(self, message: Message) -> None:
        """Persist a Message — one turn within a Conversation."""
        self._messages[message.id] = message

    def find_by_conversation_id(self, conversation_id: ConversationId) -> list[Message]:
        """Return every Message belonging to the given Conversation, in
        chronological order (by created_at)."""
        matches = [
            message
            for message in self._messages.values()
            if message.conversation_id == conversation_id
        ]
        return sorted(matches, key=lambda message: message.created_at)

    def find_by_id(self, message_id: MessageId) -> Message | None:
        """Return the Message with the given id, or None if it doesn't
        exist."""
        return self._messages.get(message_id)
