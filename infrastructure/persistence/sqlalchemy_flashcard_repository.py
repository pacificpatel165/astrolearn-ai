"""SQLAlchemy-backed FlashcardRepository adapter."""

from __future__ import annotations

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.assessment.src.aggregates.flashcard import Flashcard
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .flashcard_mapper import to_model
from .models.flashcard_model import FlashcardModel


class SqlAlchemyFlashcardRepository:
    """Postgres-backed implementation of the Assessment domain's
    FlashcardRepository port, via SQLAlchemy.

    Same shape and same "save only" reasoning as
    `SqlAlchemyQuizRepository` — see that adapter's own docstring.
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def save(self, flashcard: Flashcard) -> None:
        """Persist a new Flashcard."""
        try:
            model = self._session.get(FlashcardModel, flashcard.id.value)

            if model is None:
                self._session.add(to_model(flashcard))

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)
