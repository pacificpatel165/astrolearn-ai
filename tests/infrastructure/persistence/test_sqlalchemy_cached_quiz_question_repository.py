"""Integration tests for SqlAlchemyCachedQuizQuestionRepository
(Assessment Batch-05).

Same non-hermetic, skip-if-Postgres-unreachable pattern as
test_sqlalchemy_quiz_attempt_repository.py; see that file's own
docstring for the full rationale.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.assessment.src.aggregates import CachedQuizQuestion
from domains.assessment.src.repositories import CachedQuizQuestionRepository
from infrastructure.config import get_settings
from infrastructure.persistence import (
    Base,
    CachedQuizQuestionModel,
    SqlAlchemyCachedQuizQuestionRepository,
)


def _make_cached_question(source_fact_id: str = "fact-1") -> CachedQuizQuestion:
    return CachedQuizQuestion.create(
        source_fact_id=source_fact_id,
        question="How many moons does Mars have?",
        distractors=["One.", "Three.", "None."],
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
            "SqlAlchemyCachedQuizQuestionRepository integration tests."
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
    db_session.query(CachedQuizQuestionModel).delete()
    db_session.commit()
    db_session.close()


class TestSatisfiesPort:
    def test_sqlalchemy_repository_satisfies_the_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(
            SqlAlchemyCachedQuizQuestionRepository(session),
            CachedQuizQuestionRepository,
        )


class TestSave:
    def test_save_then_reload_round_trips_the_cached_question(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyCachedQuizQuestionRepository(session)
        cached = _make_cached_question()

        repository.save(cached)

        model = session.get(CachedQuizQuestionModel, cached.id.value)
        assert model is not None
        assert model.source_fact_id == "fact-1"
        assert model.question == "How many moons does Mars have?"
        assert model.distractors == ["One.", "Three.", "None."]

    def test_saving_the_same_entry_twice_does_not_duplicate_the_row(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyCachedQuizQuestionRepository(session)
        cached = _make_cached_question()

        repository.save(cached)
        repository.save(cached)

        row_count = session.query(CachedQuizQuestionModel).count()

        assert row_count == 1

    def test_a_second_fact_id_cannot_be_cached_twice(self, session: Session) -> None:
        """The unique index on source_fact_id is a real schema-level
        invariant, not just an application-layer convention — a second,
        *different* cache row for the same Fact must fail to insert.
        """
        repository = SqlAlchemyCachedQuizQuestionRepository(session)
        repository.save(_make_cached_question(source_fact_id="fact-1"))

        duplicate = _make_cached_question(source_fact_id="fact-1")

        with pytest.raises(Exception):  # noqa: B017 - PersistenceException wraps IntegrityError
            repository.save(duplicate)


class TestFindBySourceFactId:
    def test_returns_none_when_nothing_cached(self, session: Session) -> None:
        repository = SqlAlchemyCachedQuizQuestionRepository(session)

        assert repository.find_by_source_fact_id("fact-1") is None

    def test_returns_the_cached_question_for_that_fact(self, session: Session) -> None:
        repository = SqlAlchemyCachedQuizQuestionRepository(session)
        cached = _make_cached_question(source_fact_id="fact-1")
        repository.save(cached)

        result = repository.find_by_source_fact_id("fact-1")

        assert result is not None
        assert result.id == cached.id
        assert result.question == cached.question
