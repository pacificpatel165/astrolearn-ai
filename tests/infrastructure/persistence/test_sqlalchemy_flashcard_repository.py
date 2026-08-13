"""Integration tests for SqlAlchemyFlashcardRepository (Assessment
Batch-02).

Same pattern as `test_sqlalchemy_quiz_repository.py` — see that file's
own docstring.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.assessment.src.aggregates import Flashcard
from domains.assessment.src.repositories import FlashcardRepository
from infrastructure.config import get_settings
from infrastructure.persistence import (
    Base,
    FlashcardModel,
    SqlAlchemyFlashcardRepository,
)


def _make_flashcard(topic: str = "Mars") -> Flashcard:
    return Flashcard.create(
        topic=topic,
        front="How many moons does Mars have?",
        back="Mars has two moons: Phobos and Deimos.",
        source_fact_id="fact-1",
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
            "configured in .env — skipping SqlAlchemyFlashcardRepository "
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
    db_session.query(FlashcardModel).delete()
    db_session.commit()
    db_session.close()


class TestSatisfiesPort:
    def test_sqlalchemy_flashcard_repository_satisfies_flashcard_repository_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(SqlAlchemyFlashcardRepository(session), FlashcardRepository)


class TestSave:
    def test_save_then_reload_round_trips_the_flashcard(self, session: Session) -> None:
        repository = SqlAlchemyFlashcardRepository(session)
        flashcard = _make_flashcard()

        repository.save(flashcard)

        model = session.get(FlashcardModel, flashcard.id.value)
        assert model is not None
        assert model.topic == "Mars"
        assert model.front == "How many moons does Mars have?"
        assert model.back == "Mars has two moons: Phobos and Deimos."
        assert model.source_fact_id == "fact-1"

    def test_saving_the_same_flashcard_twice_does_not_duplicate_the_row(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyFlashcardRepository(session)
        flashcard = _make_flashcard()

        repository.save(flashcard)
        repository.save(flashcard)

        row_count = session.query(FlashcardModel).count()

        assert row_count == 1
