"""SQLAlchemy ORM model for Chunk — storage shape only.

Same separation `fact_model.py`/`document_model.py` already established.
Nothing in `domains/` ever imports this.

`document_id` is a real foreign key into `documents.id`, ON DELETE
CASCADE — a deliberate departure from the plain-unconstrained-column
shape every *cross-domain* reference (`Flashcard.source_fact_id`,
`QuizAttempt.learner_id`/`quiz_id`) uses. Those avoid a hard schema
dependency between domains on purpose; Document and Chunk are both
owned by Knowledge, and a Chunk cannot structurally exist without its
Document, so Postgres enforcing that (and cascading deletes) is free
correctness with no domain-boundary cost. Confirmed via AskUserQuestion
before building, 2026-08-24. Indexed — `find_by_document_id` is a real
query this batch needs, unlike `documents.status` (see
`document_model.py`'s own docstring).
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class ChunkModel(Base):
    """ORM row shape for the `chunks` table."""

    __tablename__ = "chunks"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    document_id: Mapped[UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    sequence_number: Mapped[int] = mapped_column(Integer())
    content: Mapped[str] = mapped_column(String(3000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"ChunkModel(id={self.id!r}, document_id={self.document_id!r}, "
            f"sequence_number={self.sequence_number})"
        )
