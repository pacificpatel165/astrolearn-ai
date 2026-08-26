"""Request/response schemas for Conversation endpoints — Batch 07."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from apps.conversation.use_cases import (
        AskQuestionResult,
        GetConversationHistoryResult,
    )
    from domains.conversation.src.aggregates import Message


class AskQuestionRequestSchema(BaseModel):
    """HTTP request body for POST /conversations/ask.

    `conversation_id` optional — omit to start a fresh Conversation,
    supply the id returned by a prior call to continue one (ADR-012's
    "multi-turn with stored history"). `min_length=1` on `question`
    only — same early, cheap rejection role `AddFactRequestSchema.content`
    plays; `MessageContent` enforces the real value rules.
    """

    question: str = Field(min_length=1)
    conversation_id: str | None = None


class AskQuestionResponseSchema(BaseModel):
    """HTTP response body for POST /conversations/ask.

    `answer_source` is the lowercase string form of `AnswerSource`
    (`"fact"`/`"chunk"`/`"general_knowledge"`) — the caller-visibility
    signal ADR-011's confidence guard exists to produce, per
    `Message.answer_source`'s own docstring.

    `message_id` (Batch 12, "Promote-to-Fact workflow"): the assistant
    Message's own id, so the GUI can call
    `POST /messages/{message_id}/promote` against the answer it just
    received, without needing a separate history fetch first just to
    learn its id.
    """

    conversation_id: str
    answer: str
    answer_source: str
    message_id: str

    @classmethod
    def from_result(cls, result: AskQuestionResult) -> AskQuestionResponseSchema:
        """Build the response projection from a use-case-level
        AskQuestionResult."""
        return cls(
            conversation_id=str(result.conversation_id),
            answer=result.answer,
            answer_source=result.answer_source.value.lower(),
            message_id=str(result.assistant_message_id),
        )


class MessageSchema(BaseModel):
    """One turn within a Conversation's history — Batch 11.

    `role`/`answer_source` are lowercased for the same reason
    `AskQuestionResponseSchema.answer_source` already is: the GUI's own
    `ChatMessage` type and CSS class names (`chat-turn--learner`/
    `chat-turn--assistant`, `answer-source.ts`'s lookup) are lowercase,
    so this schema hands back exactly the casing the frontend consumes,
    no re-mapping needed there. `answer_source` is `None` for a
    LEARNER message — mirrors `Message.answer_source`'s own docstring.

    `id` (Batch 12, "Promote-to-Fact workflow"): needed so the GUI can
    call `POST /messages/{id}/promote` for a message loaded from
    history, same reason `AskQuestionResponseSchema` gained its own
    `message_id` for a message that just came back live.
    """

    id: str
    role: str
    content: str
    answer_source: str | None
    created_at: datetime

    @classmethod
    def from_message(cls, message: Message) -> MessageSchema:
        """Build the response projection from a domain Message."""
        return cls(
            id=str(message.id),
            role=message.role.value.lower(),
            content=message.content.value,
            answer_source=(
                message.answer_source.value.lower()
                if message.answer_source is not None
                else None
            ),
            created_at=message.created_at,
        )


class ConversationHistoryResponseSchema(BaseModel):
    """HTTP response body for GET /conversations/{conversation_id}/messages
    (Batch 11) — every Message belonging to the Conversation, oldest
    first (same ordering `MessageRepository.find_by_conversation_id`'s
    own docstring guarantees).
    """

    conversation_id: str
    messages: list[MessageSchema]

    @classmethod
    def from_result(
        cls, result: GetConversationHistoryResult
    ) -> ConversationHistoryResponseSchema:
        """Build the response projection from a use-case-level
        GetConversationHistoryResult."""
        return cls(
            conversation_id=str(result.conversation_id),
            messages=[
                MessageSchema.from_message(message) for message in result.messages
            ],
        )
