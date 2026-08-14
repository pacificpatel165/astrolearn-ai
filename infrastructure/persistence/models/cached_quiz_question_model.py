"""SQLAlchemy ORM model for CachedQuizQuestion — storage shape only.

Same separation as `quiz_model.py`/`fact_model.py`: deliberately
separate from `domains.assessment.src.aggregates.CachedQuizQuestion`.
Nothing in `domains/` ever imports this.

Assessment Batch-05 (ADR-011 point 1). `source_fact_id` is `String(36)`
and unique — one cached question per Fact, enforced at the schema level
so a race between two concurrent generations for the same Fact can't
insert two rows (the second insert fails the unique constraint instead
of silently duplicating). `distractors` is stored as JSON, same
reasoning `QuizModel.questions`' own docstring gives for its embedded
list — always read/written as a whole, never queried element-by-element.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class CachedQuizQuestionModel(Base):
    """ORM row shape for the `cached_quiz_questions` table."""

    __tablename__ = "cached_quiz_questions"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    source_fact_id: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    question: Mapped[str] = mapped_column(String(500))
    distractors: Mapped[list[str]] = mapped_column(JSON)
    cached_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"CachedQuizQuestionModel(id={self.id!r}, "
            f"source_fact_id={self.source_fact_id!r})"
        )
