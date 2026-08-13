"""SQLAlchemy ORM model for Flashcard — storage shape only.

Same separation as `quiz_model.py`. Unlike `Quiz`, `Flashcard` has no
nested entity to flatten into JSON — it's a flat aggregate (front, back,
source Fact id), so this model is a plain row, same shape as
`fact_model.py`.

`source_fact_id` is stored as a plain `String(36)`, not `UUID` — same
"Assessment doesn't import Knowledge's value objects" boundary
`Flashcard.source_fact_id: str` itself already keeps (see that
aggregate's own docstring); treating it as an opaque string here avoids
this model silently assuming every source id is a UUID.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class FlashcardModel(Base):
    """ORM row shape for the `flashcards` table."""

    __tablename__ = "flashcards"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    topic: Mapped[str] = mapped_column(String(100), index=True)
    front: Mapped[str] = mapped_column(String(500))
    back: Mapped[str] = mapped_column(String(500))
    source_fact_id: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"FlashcardModel(id={self.id!r}, topic={self.topic!r})"
