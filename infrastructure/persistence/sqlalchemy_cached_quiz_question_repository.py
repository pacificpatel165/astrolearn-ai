"""SQLAlchemy-backed CachedQuizQuestionRepository adapter."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.assessment.src.aggregates.cached_quiz_question import CachedQuizQuestion
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .cached_quiz_question_mapper import to_domain, to_model
from .models.cached_quiz_question_model import CachedQuizQuestionModel


class SqlAlchemyCachedQuizQuestionRepository:
    """Postgres-backed implementation of the Assessment domain's
    CachedQuizQuestionRepository port, via SQLAlchemy.

    Same shape and reasoning as `SqlAlchemyQuizAttemptRepository` — see
    that adapter's own docstring. `find_by_source_fact_id` relies on
    the `cached_quiz_questions.source_fact_id` unique index (see that
    model's own docstring) for the lookup to stay cheap as the table
    grows.
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def find_by_source_fact_id(self, source_fact_id: str) -> CachedQuizQuestion | None:
        """Return the cached question for a Fact, or None."""
        try:
            statement = select(CachedQuizQuestionModel).where(
                CachedQuizQuestionModel.source_fact_id == source_fact_id
            )
            model = self._session.execute(statement).scalar_one_or_none()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None

    def save(self, cached_question: CachedQuizQuestion) -> None:
        """Persist a newly cached question."""
        try:
            model = self._session.get(CachedQuizQuestionModel, cached_question.id.value)

            if model is None:
                self._session.add(to_model(cached_question))

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)
