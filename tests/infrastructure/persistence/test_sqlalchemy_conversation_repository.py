"""Integration tests for SqlAlchemyConversationRepository (Conversation
Batch-06).

Same non-hermetic, skip-if-Postgres-unreachable pattern as
test_sqlalchemy_document_repository.py; see that file's own docstring
for the full rationale.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.conversation.src.aggregates import Conversation
from domains.conversation.src.repositories import ConversationRepository
from domains.conversation.src.value_objects import ConversationId
from infrastructure.config import get_settings
from infrastructure.persistence import (
    Base,
    ConversationModel,
    SqlAlchemyConversationRepository,
)


def _make_conversation(learner_id: str = "learner-1") -> Conversation:
    return Conversation.create(learner_id=learner_id)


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
            "configured in .env — skipping SqlAlchemyConversationRepository "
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
    db_session.query(ConversationModel).delete()
    db_session.commit()
    db_session.close()


class TestSatisfiesPort:
    def test_sqlalchemy_conversation_repository_satisfies_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(
            SqlAlchemyConversationRepository(session), ConversationRepository
        )


class TestSaveAndFindById:
    def test_save_then_find_by_id_round_trips_the_conversation(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyConversationRepository(session)
        conversation = _make_conversation()

        repository.save(conversation)
        found = repository.find_by_id(conversation.id)

        assert found is not None
        assert found.id == conversation.id
        assert found.learner_id == conversation.learner_id
        assert found.started_at == conversation.started_at

    def test_find_by_id_returns_none_when_not_found(self, session: Session) -> None:
        repository = SqlAlchemyConversationRepository(session)

        assert repository.find_by_id(ConversationId.new()) is None


class TestSaveDoesNotDuplicate:
    def test_saving_the_same_conversation_twice_does_not_duplicate_the_row(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyConversationRepository(session)
        conversation = _make_conversation()

        repository.save(conversation)
        repository.save(conversation)

        row_count = session.query(ConversationModel).count()

        assert row_count == 1
