"""Contract tests for the MessageRepository port.

Same convention test_chunk_repository_contract.py established: written
against the port's contract, exercising InMemoryMessageRepository — a
future real adapter's assertions should hold against these same tests.
"""

from __future__ import annotations

import time

from domains.conversation.src.aggregates import Message
from domains.conversation.src.repositories import MessageRepository
from domains.conversation.src.value_objects import (
    ConversationId,
    MessageContent,
    MessageId,
    MessageRole,
)

from .in_memory_message_repository import InMemoryMessageRepository


def _make_message(
    conversation_id: ConversationId, content: str = "What is Mars?"
) -> Message:
    return Message.create(
        conversation_id=conversation_id,
        role=MessageRole.LEARNER,
        content=MessageContent.from_string(content),
    )


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_message_repository_protocol(self) -> None:
        repository = InMemoryMessageRepository()

        assert isinstance(repository, MessageRepository)


class TestSaveAndFindByConversationId:
    def test_save_then_find_by_conversation_id_returns_them_in_order(self) -> None:
        repository = InMemoryMessageRepository()
        conversation_id = ConversationId.new()
        first = _make_message(conversation_id, content="first question")
        time.sleep(0.001)
        second = _make_message(conversation_id, content="second question")

        repository.save(second)
        repository.save(first)

        results = repository.find_by_conversation_id(conversation_id)

        assert [message.id for message in results] == [first.id, second.id]

    def test_returns_only_messages_matching_the_conversation(self) -> None:
        repository = InMemoryMessageRepository()
        conversation_id = ConversationId.new()
        other_conversation_id = ConversationId.new()
        matching = _make_message(conversation_id)
        other = _make_message(other_conversation_id)

        repository.save(matching)
        repository.save(other)

        results = repository.find_by_conversation_id(conversation_id)

        assert results == [matching]

    def test_returns_empty_list_when_nothing_saved(self) -> None:
        repository = InMemoryMessageRepository()

        assert repository.find_by_conversation_id(ConversationId.new()) == []


class TestFindById:
    """Batch 12 ("Promote-to-Fact workflow") — looking up one Message
    directly by id, not the whole Conversation it belongs to."""

    def test_returns_the_saved_message(self) -> None:
        repository = InMemoryMessageRepository()
        message = _make_message(ConversationId.new())

        repository.save(message)

        found = repository.find_by_id(message.id)
        assert found == message

    def test_returns_none_for_an_unknown_id(self) -> None:
        repository = InMemoryMessageRepository()

        assert repository.find_by_id(MessageId.new()) is None
