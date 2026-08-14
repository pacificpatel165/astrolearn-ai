"""SQLAlchemy-backed CachedFlashcardFrontRepository adapter."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.assessment.src.aggregates.cached_flashcard_front import (
    CachedFlashcardFront,
)
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .cached_flashcard_front_mapper import to_domain, to_model
from .models.cached_flashcard_front_model import CachedFlashcardFrontModel


class SqlAlchemyCachedFlashcardFrontRepository:
    """Postgres-backed implementation of the Assessment domain's
    CachedFlashcardFrontRepository port, via SQLAlchemy. Exact parallel
    to `SqlAlchemyCachedQuizQuestionRepository` — see that adapter's own
    docstring.
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def find_by_source_fact_id(
        self, source_fact_id: str
    ) -> CachedFlashcardFront | None:
        """Return the cached front for a Fact, or None."""
        try:
            statement = select(CachedFlashcardFrontModel).where(
                CachedFlashcardFrontModel.source_fact_id == source_fact_id
            )
            model = self._session.execute(statement).scalar_one_or_none()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None

    def save(self, cached_front: CachedFlashcardFront) -> None:
        """Persist a newly cached front."""
        try:
            model = self._session.get(CachedFlashcardFrontModel, cached_front.id.value)

            if model is None:
                self._session.add(to_model(cached_front))

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)
