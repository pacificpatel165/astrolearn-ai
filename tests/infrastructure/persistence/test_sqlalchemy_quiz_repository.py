"""Integration tests for SqlAlchemyQuizRepository (Assessment Batch-02).

Same non-hermetic, skip-if-Postgres-unreachable pattern as
test_sqlalchemy_fact_repository.py; see that file's own docstring for
the full rationale. Separate `engine`/`session` fixtures here rather
than sharing theirs, since `quizzes` is independent of every other
table and each test file should be runnable on its own.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.assessment.src.aggregates import Quiz
from domains.assessment.src.entities import QuizQuestion
from domains.assessment.src.repositories import QuizRepository
from infrastructure.config import get_settings
from infrastructure.persistence import Base, QuizModel, SqlAlchemyQuizRepository


def _make_quiz(topic: str = "Mars", question_count: int = 1) -> Quiz:
    questions = [
        QuizQuestion.create(
            question="How many moons does Mars have?",
            correct_answer="Mars has two moons: Phobos and Deimos.",
            distractors=["One moon.", "Three moons.", "No moons."],
            source_fact_id=f"fact-{i}",
        )
        for i in range(question_count)
    ]
    return Quiz.create(topic=topic, questions=questions)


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
            "configured in .env — skipping SqlAlchemyQuizRepository "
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
    db_session.query(QuizModel).delete()
    db_session.commit()
    db_session.close()


class TestSatisfiesPort:
    def test_sqlalchemy_quiz_repository_satisfies_quiz_repository_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(SqlAlchemyQuizRepository(session), QuizRepository)


class TestSave:
    def test_save_then_reload_round_trips_the_quiz(self, session: Session) -> None:
        repository = SqlAlchemyQuizRepository(session)
        quiz = _make_quiz(question_count=2)

        repository.save(quiz)

        model = session.get(QuizModel, quiz.id.value)
        assert model is not None
        assert model.topic == "Mars"
        assert len(model.questions) == 2
        assert model.questions[0]["correct_answer"] == (
            "Mars has two moons: Phobos and Deimos."
        )

    def test_saving_the_same_quiz_twice_does_not_duplicate_the_row(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyQuizRepository(session)
        quiz = _make_quiz()

        repository.save(quiz)
        repository.save(quiz)

        row_count = session.query(QuizModel).count()

        assert row_count == 1
