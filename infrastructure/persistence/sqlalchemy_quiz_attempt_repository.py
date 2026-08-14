"""SQLAlchemy-backed QuizAttemptRepository adapter."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.analytics.src.aggregates.quiz_attempt import QuizAttempt
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .models.quiz_attempt_model import QuizAttemptModel
from .quiz_attempt_mapper import to_domain, to_model


class SqlAlchemyQuizAttemptRepository:
    """Postgres-backed implementation of the Analytics domain's
    QuizAttemptRepository port, via SQLAlchemy.

    Same shape and reasoning as `SqlAlchemyQuizRepository`: satisfies
    `domains.analytics.src.repositories.QuizAttemptRepository`
    structurally, never imports or references that Protocol, and takes
    a `Session` through the constructor rather than opening one itself.

    All three port methods, from this first real adapter — same "this
    domain's whole point is reporting" reasoning the port's own
    docstring gives (Analytics Batch-01), now carried into the real
    adapter.
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def save(self, attempt: QuizAttempt) -> None:
        """Persist a new QuizAttempt.

        Same insert-vs-update decision every other repository here
        makes, even though nothing mutates a `QuizAttempt` after
        recording today (create-and-done, same as `Quiz`/`Fact`).
        """
        try:
            model = self._session.get(QuizAttemptModel, attempt.id.value)

            if model is None:
                self._session.add(to_model(attempt))

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)

    def find_by_learner(self, learner_id: str) -> list[QuizAttempt]:
        """Return every QuizAttempt for the given learner, oldest
        `completed_at` first — same ordering convention
        `InMemoryQuizAttemptRepository` already used.
        """
        try:
            statement = (
                select(QuizAttemptModel)
                .where(QuizAttemptModel.learner_id == learner_id)
                .order_by(QuizAttemptModel.completed_at.asc())
            )
            models = self._session.execute(statement).scalars().all()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return [to_domain(model) for model in models]

    def find_all(self) -> list[QuizAttempt]:
        """Return every QuizAttempt, oldest `completed_at` first."""
        try:
            statement = select(QuizAttemptModel).order_by(
                QuizAttemptModel.completed_at.asc()
            )
            models = self._session.execute(statement).scalars().all()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return [to_domain(model) for model in models]
