"""Integration tests for SqlAlchemyCachedFlashcardFrontRepository
(Assessment Batch-05). Exact parallel to
test_sqlalchemy_cached_quiz_question_repository.py.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.assessment.src.aggregates import CachedFlashcardFront
from domains.assessment.src.repositories import CachedFlashcardFrontRepository
from infrastructure.config import get_settings
from infrastructure.persistence import (
    Base,
    CachedFlashcardFrontModel,
    SqlAlchemyCachedFlashcardFrontRepository,
)


def _make_cached_front(source_fact_id: str = "fact-1") -> CachedFlashcardFront:
    return CachedFlashcardFront.create(
        source_fact_id=source_fact_id, front="How many moons does Mars have?"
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
            "configured in .env — skipping "
            "SqlAlchemyCachedFlashcardFrontRepository integration tests."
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
    db_session.query(CachedFlashcardFrontModel).delete()
    db_session.commit()
    db_session.close()


class TestSatisfiesPort:
    def test_sqlalchemy_repository_satisfies_the_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(
            SqlAlchemyCachedFlashcardFrontRepository(session),
            CachedFlashcardFrontRepository,
        )


class TestSave:
    def test_save_then_reload_round_trips_the_cached_front(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyCachedFlashcardFrontRepository(session)
        cached = _make_cached_front()

        repository.save(cached)

        model = session.get(CachedFlashcardFrontModel, cached.id.value)
        assert model is not None
        assert model.source_fact_id == "fact-1"
        assert model.front == "How many moons does Mars have?"

    def test_saving_the_same_entry_twice_does_not_duplicate_the_row(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyCachedFlashcardFrontRepository(session)
        cached = _make_cached_front()

        repository.save(cached)
        repository.save(cached)

        row_count = session.query(CachedFlashcardFrontModel).count()

        assert row_count == 1

    def test_a_second_fact_id_cannot_be_cached_twice(self, session: Session) -> None:
        repository = SqlAlchemyCachedFlashcardFrontRepository(session)
        repository.save(_make_cached_front(source_fact_id="fact-1"))

        duplicate = _make_cached_front(source_fact_id="fact-1")

        with pytest.raises(Exception):  # noqa: B017 - PersistenceException wraps IntegrityError
            repository.save(duplicate)


class TestFindBySourceFactId:
    def test_returns_none_when_nothing_cached(self, session: Session) -> None:
        repository = SqlAlchemyCachedFlashcardFrontRepository(session)

        assert repository.find_by_source_fact_id("fact-1") is None

    def test_returns_the_cached_front_for_that_fact(self, session: Session) -> None:
        repository = SqlAlchemyCachedFlashcardFrontRepository(session)
        cached = _make_cached_front(source_fact_id="fact-1")
        repository.save(cached)

        result = repository.find_by_source_fact_id("fact-1")

        assert result is not None
        assert result.id == cached.id
        assert result.front == cached.front
