"""End-to-end tests for the GetConversationHistory use case (Batch 11,
"Resume conversation").
"""

from __future__ import annotations

import pytest

from apps.conversation.use_cases import (
    GetConversationHistory,
    GetConversationHistoryRequest,
)
from domains.conversation.src.aggregates import Conversation, Message
from domains.conversation.src.exceptions import (
    ConversationAccessDeniedError,
    ConversationNotFoundError,
)
from domains.conversation.src.value_objects import (
    AnswerSource,
    ConversationId,
    MessageContent,
    MessageRole,
)
from domains.conversation.tests.repositories.in_memory_conversation_repository import (
    InMemoryConversationRepository,
)
from domains.conversation.tests.repositories.in_memory_message_repository import (
    InMemoryMessageRepository,
)


@pytest.fixture
def conversation_repository() -> InMemoryConversationRepository:
    return InMemoryConversationRepository()


@pytest.fixture
def message_repository() -> InMemoryMessageRepository:
    return InMemoryMessageRepository()


def _make_use_case(
    *,
    conversation_repository: InMemoryConversationRepository,
    message_repository: InMemoryMessageRepository,
) -> GetConversationHistory:
    return GetConversationHistory(
        conversation_repository=conversation_repository,
        message_repository=message_repository,
    )


class TestGetConversationHistory:
    def test_returns_every_message_in_order(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
    ) -> None:
        conversation = Conversation.create(learner_id="learner-1")
        conversation_repository.save(conversation)

        learner_message = Message.create(
            conversation_id=conversation.id,
            role=MessageRole.LEARNER,
            content=MessageContent.from_string("What is Mars?"),
        )
        assistant_message = Message.create(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content=MessageContent.from_string("Mars is the fourth planet."),
            answer_source=AnswerSource.GENERAL_KNOWLEDGE,
        )
        message_repository.save(learner_message)
        message_repository.save(assistant_message)

        use_case = _make_use_case(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
        )

        result = use_case.execute(
            GetConversationHistoryRequest(
                conversation_id=conversation.id, learner_id="learner-1"
            )
        )

        assert result.conversation_id == conversation.id
        assert [message.id for message in result.messages] == [
            learner_message.id,
            assistant_message.id,
        ]

    def test_returns_an_empty_list_for_a_conversation_with_no_messages(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
    ) -> None:
        conversation = Conversation.create(learner_id="learner-1")
        conversation_repository.save(conversation)

        use_case = _make_use_case(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
        )

        result = use_case.execute(
            GetConversationHistoryRequest(
                conversation_id=conversation.id, learner_id="learner-1"
            )
        )

        assert result.messages == []

    def test_raises_when_conversation_id_does_not_exist(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
    ) -> None:
        use_case = _make_use_case(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
        )

        with pytest.raises(ConversationNotFoundError):
            use_case.execute(
                GetConversationHistoryRequest(
                    conversation_id=ConversationId.new(), learner_id="learner-1"
                )
            )

    def test_raises_when_conversation_belongs_to_a_different_learner(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
    ) -> None:
        conversation = Conversation.create(learner_id="learner-1")
        conversation_repository.save(conversation)

        use_case = _make_use_case(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
        )

        with pytest.raises(ConversationAccessDeniedError):
            use_case.execute(
                GetConversationHistoryRequest(
                    conversation_id=conversation.id, learner_id="learner-2"
                )
            )
