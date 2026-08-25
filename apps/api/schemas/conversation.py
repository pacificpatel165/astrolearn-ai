"""Request/response schemas for Conversation endpoints — Batch 07."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from apps.conversation.use_cases import AskQuestionResult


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
    """

    conversation_id: str
    answer: str
    answer_source: str

    @classmethod
    def from_result(cls, result: AskQuestionResult) -> AskQuestionResponseSchema:
        """Build the response projection from a use-case-level
        AskQuestionResult."""
        return cls(
            conversation_id=str(result.conversation_id),
            answer=result.answer,
            answer_source=result.answer_source.value.lower(),
        )
