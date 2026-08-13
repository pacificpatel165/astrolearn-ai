"""SQLAlchemy ORM model for Quiz — storage shape only.

Same separation `fact_model.py`/`identity_model.py` already established:
deliberately separate from `domains.assessment.src.aggregates.Quiz`,
expressing storage shape only. Nothing in `domains/` ever imports this.

Assessment Batch-02: the real home for Quizzes, replacing Batch-01's
in-memory fake.

**Questions are stored as an embedded JSON snapshot**, not a normalized
`quiz_questions` table with a `quiz_id` foreign key — same reasoning
`IdentityModel.roles`' own docstring already gives: a `QuizQuestion`
is always read and written together with its owning `Quiz` (there is
no "list questions for quiz X independently" query anywhere in this
codebase, and `QuizQuestion` is an entity, not its own aggregate — see
that entity's own docstring), so a relational table would model access
patterns nothing asks for yet. Revisit if a future use case needs to
query into questions directly (e.g. "which question did the learner get
wrong" analytics).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class QuizModel(Base):
    """ORM row shape for the `quizzes` table."""

    __tablename__ = "quizzes"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    topic: Mapped[str] = mapped_column(String(100), index=True)
    questions: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"QuizModel(id={self.id!r}, topic={self.topic!r})"
