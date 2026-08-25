"""Tests for Conversation.create()."""

from __future__ import annotations

from domains.conversation.src.aggregates import Conversation


def _make_conversation(learner_id: str = "learner-1") -> Conversation:
    return Conversation.create(learner_id=learner_id)


class TestConversationCreate:
    def test_assigns_a_new_id(self) -> None:
        first = _make_conversation()
        second = _make_conversation()

        assert first.id != second.id

    def test_stores_learner_id(self) -> None:
        conversation = _make_conversation("learner-42")

        assert conversation.learner_id == "learner-42"

    def test_sets_started_at(self) -> None:
        conversation = _make_conversation()

        assert conversation.started_at is not None

    def test_two_conversations_for_the_same_learner_are_not_equal(self) -> None:
        """Equality is by identity, not value — same convention every
        other aggregate in this codebase follows."""
        first = _make_conversation("learner-1")
        second = _make_conversation("learner-1")

        assert first != second
