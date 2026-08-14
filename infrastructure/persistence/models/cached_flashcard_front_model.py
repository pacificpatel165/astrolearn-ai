"""SQLAlchemy ORM model for CachedFlashcardFront — storage shape only.

Exact parallel to `cached_quiz_question_model.py` — see that model's
own docstring. No `distractors`/JSON column needed here: a flashcard
front is a single string, same flat shape `flashcard_model.py` already
has for `front`/`back`.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class CachedFlashcardFrontModel(Base):
    """ORM row shape for the `cached_flashcard_fronts` table."""

    __tablename__ = "cached_flashcard_fronts"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    source_fact_id: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    front: Mapped[str] = mapped_column(String(500))
    cached_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"CachedFlashcardFrontModel(id={self.id!r}, "
            f"source_fact_id={self.source_fact_id!r})"
        )
