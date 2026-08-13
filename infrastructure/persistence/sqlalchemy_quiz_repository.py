"""SQLAlchemy-backed QuizRepository adapter."""

from __future__ import annotations

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.assessment.src.aggregates.quiz import Quiz
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .models.quiz_model import QuizModel
from .quiz_mapper import to_model


class SqlAlchemyQuizRepository:
    """Postgres-backed implementation of the Assessment domain's
    QuizRepository port, via SQLAlchemy.

    Same shape and reasoning as `SqlAlchemyFactRepository`: satisfies
    `domains.assessment.src.repositories.QuizRepository` structurally,
    never imports or references that Protocol, and takes a `Session`
    through the constructor rather than opening one itself.

    `save` only — same "add it when something asks for it" discipline
    the port's own docstring follows; no `find_*` method exists yet.
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def save(self, quiz: Quiz) -> None:
        """Persist a new Quiz.

        Same insert-vs-update decision every other repository here
        makes, even though nothing mutates a `Quiz` after generation
        today (Batch-01's aggregate is create-and-done, same as `Fact`).
        """
        try:
            model = self._session.get(QuizModel, quiz.id.value)

            if model is None:
                self._session.add(to_model(quiz))

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)
