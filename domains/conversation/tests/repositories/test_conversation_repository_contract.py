"""Contract tests for the ConversationRepository port.

Same convention test_document_repository_contract.py established:
written against the port's contract, exercising
InMemoryConversationRepository — a future real adapter's assertions
should hold against these same tests.
"""

from __future__ import annotations

from domains.conversation.src.aggregates import Conversation
from domains.conversation.src.repositories import ConversationRepository
from domains.conversation.src.value_objects import ConversationId

from .in_memory_conversation_repository import InMemoryConversationRepository


def _make_conversation(learner_id: str = "learner-1") -> Conversation:
    return Conversation.create(learner_id=learner_id)


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_conversation_repository_protocol(
        self,
    ) -> None:
        repository = InMemoryConversationRepository()

        assert isinstance(repository, ConversationRepository)


class TestSaveAndFindById:
    def test_save_then_find_by_id_returns_the_conversation(self) -> None:
        repository = InMemoryConversationRepository()
        conversation = _make_conversation()

        repository.save(conversation)

        assert repository.find_by_id(conversation.id) == conversation

    def test_find_by_id_returns_none_when_not_found(self) -> None:
        repository = InMemoryConversationRepository()

        assert repository.find_by_id(ConversationId.new()) is None
