"""In-memory fake implementing ConversationRepository, for tests only.

Not a production adapter — same purpose InMemoryDocumentRepository
serves. A real SQLAlchemy-backed adapter is this same batch's own
persistence layer (see sqlalchemy_conversation_repository.py).
"""

from __future__ import annotations

from domains.conversation.src.aggregates.conversation import Conversation
from domains.conversation.src.value_objects.conversation_id import ConversationId


class InMemoryConversationRepository:
    """Dictionary-backed stand-in for the ConversationRepository port."""

    def __init__(self) -> None:
        self._conversations: dict[ConversationId, Conversation] = {}

    def save(self, conversation: Conversation) -> None:
        """Persist a Conversation — a new chat session."""
        self._conversations[conversation.id] = conversation

    def find_by_id(self, conversation_id: ConversationId) -> Conversation | None:
        """Return the Conversation with the given id, or None if it
        doesn't exist."""
        return self._conversations.get(conversation_id)
