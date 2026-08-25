"""Tests for Message.create() and its role/answer_source invariant."""

from __future__ import annotations

import pytest

from domains.conversation.src.aggregates import Message
from domains.conversation.src.exceptions import InvalidMessageProvenanceError
from domains.conversation.src.value_objects import (
    AnswerSource,
    ConversationId,
    MessageContent,
    MessageRole,
)


def _make_learner_message(
    conversation_id: ConversationId | None = None, content: str = "What is Mars?"
) -> Message:
    return Message.create(
        conversation_id=conversation_id or ConversationId.new(),
        role=MessageRole.LEARNER,
        content=MessageContent.from_string(content),
    )


def _make_assistant_message(
    conversation_id: ConversationId | None = None,
    content: str = "Mars is the fourth planet from the Sun.",
    answer_source: AnswerSource = AnswerSource.FACT,
) -> Message:
    return Message.create(
        conversation_id=conversation_id or ConversationId.new(),
        role=MessageRole.ASSISTANT,
        content=MessageContent.from_string(content),
        answer_source=answer_source,
    )


class TestMessageCreate:
    def test_assigns_a_new_id(self) -> None:
        first = _make_learner_message()
        second = _make_learner_message()

        assert first.id != second.id

    def test_stores_conversation_id_role_and_content(self) -> None:
        conversation_id = ConversationId.new()

        message = _make_learner_message(conversation_id, content="What is Mars?")

        assert message.conversation_id == conversation_id
        assert message.role == MessageRole.LEARNER
        assert message.content.value == "What is Mars?"

    def test_sets_created_at(self) -> None:
        message = _make_learner_message()

        assert message.created_at is not None

    def test_learner_message_has_no_answer_source_by_default(self) -> None:
        message = _make_learner_message()

        assert message.answer_source is None

    def test_assistant_message_stores_its_answer_source(self) -> None:
        message = _make_assistant_message(answer_source=AnswerSource.CHUNK)

        assert message.answer_source == AnswerSource.CHUNK

    def test_two_messages_with_the_same_content_are_not_equal(self) -> None:
        """Equality is by identity, not value — same convention every
        other aggregate in this codebase follows."""
        conversation_id = ConversationId.new()

        first = _make_learner_message(conversation_id)
        second = _make_learner_message(conversation_id)

        assert first != second


class TestMessageProvenanceInvariant:
    def test_raises_when_learner_message_carries_an_answer_source(self) -> None:
        with pytest.raises(InvalidMessageProvenanceError):
            Message.create(
                conversation_id=ConversationId.new(),
                role=MessageRole.LEARNER,
                content=MessageContent.from_string("What is Mars?"),
                answer_source=AnswerSource.FACT,
            )

    def test_raises_when_assistant_message_has_no_answer_source(self) -> None:
        with pytest.raises(InvalidMessageProvenanceError):
            Message.create(
                conversation_id=ConversationId.new(),
                role=MessageRole.ASSISTANT,
                content=MessageContent.from_string("Mars is the fourth planet."),
            )
