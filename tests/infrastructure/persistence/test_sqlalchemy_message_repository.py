"""Integration tests for SqlAlchemyMessageRepository (Conversation
Batch-06).

Same non-hermetic, skip-if-Postgres-unreachable pattern as
test_sqlalchemy_chunk_repository.py. `messages` has a real foreign key
into `conversations` (ON DELETE CASCADE) — every test here saves a real
Conversation first, same as the deferred AskQuestion use case would.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.conversation.src.aggregates import Conversation, Message
from domains.conversation.src.repositories import MessageRepository
from domains.conversation.src.value_objects import (
    AnswerSource,
    ConversationId,
    MessageContent,
    MessageId,
    MessageRole,
)
from infrastructure.config import get_settings
from infrastructure.persistence import (
    Base,
    ConversationModel,
    MessageModel,
    SqlAlchemyConversationRepository,
    SqlAlchemyMessageRepository,
)


def _make_learner_message(
    conversation_id: ConversationId, content: str = "What is Mars?"
) -> Message:
    return Message.create(
        conversation_id=conversation_id,
        role=MessageRole.LEARNER,
        content=MessageContent.from_string(content),
    )


def _make_assistant_message(
    conversation_id: ConversationId,
    content: str = "Mars is the fourth planet from the Sun.",
) -> Message:
    return Message.create(
        conversation_id=conversation_id,
        role=MessageRole.ASSISTANT,
        content=MessageContent.from_string(content),
        answer_source=AnswerSource.FACT,
    )


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    settings = get_settings()
    database_url = settings.persistence.database_url

    try:
        probe = create_engine(database_url, future=True)
        with probe.connect():
            pass
        probe.dispose()
    except OperationalError:
        pytest.skip(
            "Postgres is not reachable at the PERSISTENCE__* settings "
            "configured in .env — skipping SqlAlchemyMessageRepository "
            "integration tests."
        )

    db_engine = create_engine(database_url, future=True)
    Base.metadata.create_all(db_engine)

    yield db_engine

    db_engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    db_session = session_factory()

    yield db_session

    db_session.rollback()
    # messages first — conversations.id is referenced by
    # messages.conversation_id (ON DELETE CASCADE covers a real delete,
    # but this teardown does a bulk `.delete()` query, which bypasses
    # ORM-level cascade handling the same way
    # test_sqlalchemy_chunk_repository.py's teardown already does).
    db_session.query(MessageModel).delete()
    db_session.query(ConversationModel).delete()
    db_session.commit()
    db_session.close()


def _save_conversation(session: Session) -> ConversationId:
    conversation = Conversation.create(learner_id="learner-1")
    SqlAlchemyConversationRepository(session).save(conversation)
    return conversation.id


class TestSatisfiesPort:
    def test_sqlalchemy_message_repository_satisfies_message_repository_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(SqlAlchemyMessageRepository(session), MessageRepository)


class TestSaveAndFindByConversationId:
    def test_save_then_find_by_conversation_id_returns_them_in_order(
        self, session: Session
    ) -> None:
        conversation_id = _save_conversation(session)
        repository = SqlAlchemyMessageRepository(session)
        learner_message = _make_learner_message(conversation_id)
        assistant_message = _make_assistant_message(conversation_id)

        repository.save(assistant_message)
        repository.save(learner_message)

        found = repository.find_by_conversation_id(conversation_id)

        assert [message.id for message in found] == [
            learner_message.id,
            assistant_message.id,
        ]

    def test_round_trips_role_content_and_answer_source(self, session: Session) -> None:
        conversation_id = _save_conversation(session)
        repository = SqlAlchemyMessageRepository(session)
        assistant_message = _make_assistant_message(conversation_id)

        repository.save(assistant_message)
        found = repository.find_by_conversation_id(conversation_id)[0]

        assert found.role == MessageRole.ASSISTANT
        assert found.content.value == assistant_message.content.value
        assert found.answer_source == AnswerSource.FACT

    def test_returns_only_messages_matching_the_conversation(
        self, session: Session
    ) -> None:
        conversation_id = _save_conversation(session)
        other_conversation_id = _save_conversation(session)
        repository = SqlAlchemyMessageRepository(session)
        matching = _make_learner_message(conversation_id)
        other = _make_learner_message(other_conversation_id)

        repository.save(matching)
        repository.save(other)

        found = repository.find_by_conversation_id(conversation_id)

        assert [message.id for message in found] == [matching.id]

    def test_returns_empty_list_when_nothing_saved(self, session: Session) -> None:
        conversation_id = _save_conversation(session)
        repository = SqlAlchemyMessageRepository(session)

        assert repository.find_by_conversation_id(conversation_id) == []


class TestFindById:
    """Batch 12 ("Promote-to-Fact workflow")."""

    def test_returns_the_saved_message(self, session: Session) -> None:
        conversation_id = _save_conversation(session)
        repository = SqlAlchemyMessageRepository(session)
        message = _make_assistant_message(conversation_id)

        repository.save(message)

        found = repository.find_by_id(message.id)
        assert found is not None
        assert found.id == message.id
        assert found.content.value == message.content.value

    def test_returns_none_for_an_unknown_id(self, session: Session) -> None:
        repository = SqlAlchemyMessageRepository(session)

        assert repository.find_by_id(MessageId.new()) is None


class TestSaveDoesNotDuplicate:
    def test_saving_the_same_message_twice_does_not_duplicate_the_row(
        self, session: Session
    ) -> None:
        conversation_id = _save_conversation(session)
        repository = SqlAlchemyMessageRepository(session)
        message = _make_learner_message(conversation_id)

        repository.save(message)
        repository.save(message)

        row_count = session.query(MessageModel).count()

        assert row_count == 1
