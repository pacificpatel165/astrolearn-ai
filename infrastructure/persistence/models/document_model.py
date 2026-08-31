"""SQLAlchemy ORM model for Document — storage shape only.

Same separation `fact_model.py` already established: this is a
deliberately separate class from
`domains.knowledge.src.aggregates.Document`, expressing storage shape
only, never business behavior. Nothing in `domains/` ever imports this.

Knowledge Batch-02: the real home for Documents, replacing Batch-01's
in-memory fake `InMemoryDocumentRepository`.

No index on `status` — nothing queries by status yet (only `find_by_id`
exists as of this batch); same "add it when something asks for it"
discipline `fact_model.py`'s own docstring already follows for `topic`.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class DocumentModel(Base):
    """ORM row shape for the `documents` table."""

    __tablename__ = "documents"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    source_format: Mapped[str] = mapped_column(String(10))
    object_key: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20))
    title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Batch 21: the filename the uploader's browser sent — nullable
    # since Documents uploaded before this column existed have no real
    # value to backfill it with (see migration 0015's own docstring).
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    error_message: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"DocumentModel(id={self.id!r}, status={self.status!r})"
