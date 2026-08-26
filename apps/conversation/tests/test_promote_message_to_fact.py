"""End-to-end tests for the PromoteMessageToFact use case (Batch 12,
ADR-011 point 5).
"""

from __future__ import annotations

import pytest

from apps.conversation.use_cases import (
    PromoteMessageToFact,
    PromoteMessageToFactRequest,
)
from apps.knowledge.use_cases import AddFact
from domains.conversation.src.aggregates import Conversation, Message
from domains.conversation.src.exceptions import (
    MessageNotFoundError,
    MessageNotPromotableError,
)
from domains.conversation.src.value_objects import (
    AnswerSource,
    MessageContent,
    MessageId,
    MessageRole,
)
from domains.conversation.tests.repositories.in_memory_message_repository import (
    InMemoryMessageRepository,
)
from domains.knowledge.tests.fakes.fake_fact_indexing_queue import FakeFactIndexingQueue
from domains.knowledge.tests.repositories.in_memory_fact_repository import (
    InMemoryFactRepository,
)


@pytest.fixture
def message_repository() -> InMemoryMessageRepository:
    return InMemoryMessageRepository()


@pytest.fixture
def fact_repository() -> InMemoryFactRepository:
    return InMemoryFactRepository()


@pytest.fixture
def indexing_queue() -> FakeFactIndexingQueue:
    return FakeFactIndexingQueue()


def _make_use_case(
    *,
    message_repository: InMemoryMessageRepository,
    fact_repository: InMemoryFactRepository,
    indexing_queue: FakeFactIndexingQueue,
) -> PromoteMessageToFact:
    add_fact = AddFact(repository=fact_repository, indexing_queue=indexing_queue)
    return PromoteMessageToFact(
        message_repository=message_repository, add_fact=add_fact
    )


def _make_assistant_message(
    *,
    content: str = "Mars is the fourth planet from the Sun.",
    answer_source: AnswerSource = AnswerSource.GENERAL_KNOWLEDGE,
) -> Message:
    conversation = Conversation.create(learner_id="learner-1")
    return Message.create(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content=MessageContent.from_string(content),
        answer_source=answer_source,
    )


def _make_learner_message(content: str = "What is Mars?") -> Message:
    conversation = Conversation.create(learner_id="learner-1")
    return Message.create(
        conversation_id=conversation.id,
        role=MessageRole.LEARNER,
        content=MessageContent.from_string(content),
    )


class TestPromoteMessageToFact:
    def test_promotes_an_eligible_chunk_sourced_answer(
        self,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        indexing_queue: FakeFactIndexingQueue,
    ) -> None:
        message = _make_assistant_message(answer_source=AnswerSource.CHUNK)
        message_repository.save(message)
        use_case = _make_use_case(
            message_repository=message_repository,
            fact_repository=fact_repository,
            indexing_queue=indexing_queue,
        )

        result = use_case.execute(
            PromoteMessageToFactRequest(
                message_id=message.id,
                content="Mars is the fourth planet from the Sun.",
                topic="Mars",
            )
        )

        assert result.fact.content.value == "Mars is the fourth planet from the Sun."
        assert result.fact.topic.value == "Mars"
        assert fact_repository.find_by_id(result.fact.id) == result.fact

    def test_promotes_an_eligible_general_knowledge_answer(
        self,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        indexing_queue: FakeFactIndexingQueue,
    ) -> None:
        message = _make_assistant_message(answer_source=AnswerSource.GENERAL_KNOWLEDGE)
        message_repository.save(message)
        use_case = _make_use_case(
            message_repository=message_repository,
            fact_repository=fact_repository,
            indexing_queue=indexing_queue,
        )

        result = use_case.execute(
            PromoteMessageToFactRequest(
                message_id=message.id, content="A curated answer.", topic="Mars"
            )
        )

        assert result.fact.content.value == "A curated answer."

    def test_enqueues_indexing_same_as_a_direct_add_fact_call(
        self,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        indexing_queue: FakeFactIndexingQueue,
    ) -> None:
        message = _make_assistant_message()
        message_repository.save(message)
        use_case = _make_use_case(
            message_repository=message_repository,
            fact_repository=fact_repository,
            indexing_queue=indexing_queue,
        )

        result = use_case.execute(
            PromoteMessageToFactRequest(
                message_id=message.id, content="A curated answer.", topic="Mars"
            )
        )

        assert result.fact.id in indexing_queue.enqueued

    def test_the_admin_edited_content_is_used_not_the_messages_own_content(
        self,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        indexing_queue: FakeFactIndexingQueue,
    ) -> None:
        """Confirmed via AskUserQuestion: the promote form is editable,
        not a straight copy — an Admin might shorten a 2000-character
        chat answer to fit FactContent's 500-character cap."""
        message = _make_assistant_message(content="A very long conversational answer.")
        message_repository.save(message)
        use_case = _make_use_case(
            message_repository=message_repository,
            fact_repository=fact_repository,
            indexing_queue=indexing_queue,
        )

        result = use_case.execute(
            PromoteMessageToFactRequest(
                message_id=message.id,
                content="A shortened, edited answer.",
                topic="Mars",
            )
        )

        assert result.fact.content.value == "A shortened, edited answer."

    def test_raises_when_message_id_does_not_exist(
        self,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        indexing_queue: FakeFactIndexingQueue,
    ) -> None:
        use_case = _make_use_case(
            message_repository=message_repository,
            fact_repository=fact_repository,
            indexing_queue=indexing_queue,
        )

        with pytest.raises(MessageNotFoundError):
            use_case.execute(
                PromoteMessageToFactRequest(
                    message_id=MessageId.new(), content="Some answer.", topic="Mars"
                )
            )

    def test_raises_for_a_learner_message(
        self,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        indexing_queue: FakeFactIndexingQueue,
    ) -> None:
        message = _make_learner_message()
        message_repository.save(message)
        use_case = _make_use_case(
            message_repository=message_repository,
            fact_repository=fact_repository,
            indexing_queue=indexing_queue,
        )

        with pytest.raises(MessageNotPromotableError):
            use_case.execute(
                PromoteMessageToFactRequest(
                    message_id=message.id, content="What is Mars?", topic="Mars"
                )
            )

    def test_raises_for_an_answer_already_sourced_from_a_fact(
        self,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        indexing_queue: FakeFactIndexingQueue,
    ) -> None:
        message = _make_assistant_message(answer_source=AnswerSource.FACT)
        message_repository.save(message)
        use_case = _make_use_case(
            message_repository=message_repository,
            fact_repository=fact_repository,
            indexing_queue=indexing_queue,
        )

        with pytest.raises(MessageNotPromotableError):
            use_case.execute(
                PromoteMessageToFactRequest(
                    message_id=message.id,
                    content="Mars is the fourth planet from the Sun.",
                    topic="Mars",
                )
            )
