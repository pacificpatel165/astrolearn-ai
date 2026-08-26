"""GetConversationHistory Use Case — apps/conversation's Application
layer.

Batch 11 ("Resume conversation"): the gap named in Batch 08's own
docstring — a GUI reload had no way to fetch a Conversation's prior
turns, only ever start a fresh transcript. This is the read-only
counterpart to `AskQuestion`'s own conversation-resolution/history
logic, but returns *every* Message, not the `_MAX_HISTORY_MESSAGES`-
capped window `AskQuestion` feeds into a prompt — that cap is a
prompt-construction concern (bounding cost/size as a conversation
grows), not a display concern; the whole point of "resume" is to show
the learner everything they said, not a truncated recent slice.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.conversation.src.aggregates import Message
from domains.conversation.src.exceptions import (
    ConversationAccessDeniedError,
    ConversationNotFoundError,
)
from domains.conversation.src.repositories import (
    ConversationRepository,
    MessageRepository,
)
from domains.conversation.src.value_objects import ConversationId


@dataclass(frozen=True, slots=True)
class GetConversationHistoryRequest:
    """Input for the Get Conversation History use case.

    `learner_id` is the caller's own authenticated identity — same
    ownership check `AskQuestion._resolve_conversation` performs
    (Batch 11), so a caller can only ever read their own Conversation's
    history, not one they merely know the id of.
    """

    conversation_id: ConversationId
    learner_id: str


@dataclass(frozen=True, slots=True)
class GetConversationHistoryResult:
    """Output for the Get Conversation History use case."""

    conversation_id: ConversationId
    messages: list[Message]


class GetConversationHistory:
    """Loads every Message belonging to one Conversation, oldest first."""

    def __init__(
        self,
        *,
        conversation_repository: ConversationRepository,
        message_repository: MessageRepository,
    ) -> None:
        """Initialize with the ports this use case depends on."""
        self._conversation_repository = conversation_repository
        self._message_repository = message_repository

    def execute(
        self, request: GetConversationHistoryRequest
    ) -> GetConversationHistoryResult:
        """Return the full message history for one Conversation.

        Raises:
            ConversationNotFoundError: No Conversation exists with this
                id.
            ConversationAccessDeniedError: The Conversation exists, but
                belongs to a different learner than `request.learner_id`.
        """
        conversation = self._conversation_repository.find_by_id(request.conversation_id)

        if conversation is None:
            raise ConversationNotFoundError(
                f"No Conversation found with id '{request.conversation_id}'."
            )

        if conversation.learner_id != request.learner_id:
            raise ConversationAccessDeniedError(
                f"Conversation '{request.conversation_id}' does not "
                f"belong to this caller."
            )

        messages = self._message_repository.find_by_conversation_id(conversation.id)

        return GetConversationHistoryResult(
            conversation_id=conversation.id, messages=messages
        )
