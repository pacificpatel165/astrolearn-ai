"""Integration tests for SqlAlchemyQuizAttemptRepository (Analytics Batch B).

Same non-hermetic, skip-if-Postgres-unreachable pattern as
test_sqlalchemy_quiz_repository.py; see that file's own docstring for
the full rationale.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.analytics.src.aggregates import QuizAttempt
from domains.analytics.src.repositories import QuizAttemptRepository
from infrastructure.config import get_settings
from infrastructure.persistence import (
    Base,
    QuizAttemptModel,
    SqlAlchemyQuizAttemptRepository,
)


def _make_attempt(
    learner_id: str = "learner-1",
    quiz_id: str = "quiz-1",
    topic: str = "Mars",
    total_questions: int = 4,
    correct_count: int = 3,
) -> QuizAttempt:
    return QuizAttempt.create(
        learner_id=learner_id,
        quiz_id=quiz_id,
        topic=topic,
        total_questions=total_questions,
        correct_count=correct_count,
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
            "configured in .env — skipping SqlAlchemyQuizAttemptRepository "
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
    db_session.query(QuizAttemptModel).delete()
    db_session.commit()
    db_session.close()


class TestSatisfiesPort:
    def test_sqlalchemy_quiz_attempt_repository_satisfies_the_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(
            SqlAlchemyQuizAttemptRepository(session), QuizAttemptRepository
        )


class TestSave:
    def test_save_then_reload_round_trips_the_attempt(self, session: Session) -> None:
        repository = SqlAlchemyQuizAttemptRepository(session)
        attempt = _make_attempt(correct_count=4, total_questions=4)

        repository.save(attempt)

        model = session.get(QuizAttemptModel, attempt.id.value)
        assert model is not None
        assert model.learner_id == "learner-1"
        assert model.topic == "Mars"
        assert model.correct_count == 4
        assert model.total_questions == 4

    def test_saving_the_same_attempt_twice_does_not_duplicate_the_row(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyQuizAttemptRepository(session)
        attempt = _make_attempt()

        repository.save(attempt)
        repository.save(attempt)

        row_count = session.query(QuizAttemptModel).count()

        assert row_count == 1


class TestFindByLearner:
    def test_returns_only_attempts_matching_the_learner(self, session: Session) -> None:
        repository = SqlAlchemyQuizAttemptRepository(session)
        mine = _make_attempt(learner_id="learner-a")
        someone_elses = _make_attempt(learner_id="learner-b")
        repository.save(mine)
        repository.save(someone_elses)

        results = repository.find_by_learner("learner-a")

        assert [attempt.id for attempt in results] == [mine.id]


class TestFindAll:
    def test_returns_every_attempt(self, session: Session) -> None:
        repository = SqlAlchemyQuizAttemptRepository(session)
        first = _make_attempt(learner_id="learner-a")
        second = _make_attempt(learner_id="learner-b")
        repository.save(first)
        repository.save(second)

        results = repository.find_all()

        assert {attempt.id for attempt in results} == {first.id, second.id}
