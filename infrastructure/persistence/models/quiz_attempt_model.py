"""SQLAlchemy ORM model for QuizAttempt — storage shape only.

Same separation `quiz_model.py`/`fact_model.py` already established:
deliberately separate from `domains.analytics.src.aggregates.QuizAttempt`,
expressing storage shape only. Nothing in `domains/` ever imports this.

Batch B: the real home for QuizAttempts, replacing Analytics Batch-01's
in-memory-only fake.

`learner_id` and `topic` are both indexed — the two columns every query
this domain has today filters by (`find_by_learner` for a student's own
Progress tab, and a future per-topic rollup on top of it). `quiz_id` is
not indexed: nothing queries "every attempt at this specific Quiz" yet,
same "add it when something asks for it" discipline every other
repository in this codebase follows.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class QuizAttemptModel(Base):
    """ORM row shape for the `quiz_attempts` table."""

    __tablename__ = "quiz_attempts"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    learner_id: Mapped[str] = mapped_column(String(36), index=True)
    quiz_id: Mapped[str] = mapped_column(String(36))
    topic: Mapped[str] = mapped_column(String(100), index=True)
    total_questions: Mapped[int] = mapped_column(Integer)
    correct_count: Mapped[int] = mapped_column(Integer)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"QuizAttemptModel(id={self.id!r}, learner_id={self.learner_id!r}, "
            f"topic={self.topic!r})"
        )
