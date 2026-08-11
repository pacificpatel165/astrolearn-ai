"""SQLAlchemy ORM model for Fact — storage shape only.

Same separation `identity_model.py`/`role_model.py` already established:
this is a deliberately separate class from
`domains.knowledge.src.aggregates.Fact`, expressing storage shape only,
never business behavior. Nothing in `domains/` ever imports this.

Knowledge Batch-02: the real home for Facts, replacing the in-memory
fake `InMemoryFactRepository` Batch-01 deliberately used while the
Fact/Topic design was still settling.

**No index on `topic` yet, deliberately** — Batch-04 ("topic-aware
querying") is what actually needs to filter by topic; adding the index
now, before any query uses it, would be exactly the kind of speculative
schema decision this project's own conventions warn against (same
"don't add it until something asks for it" discipline `FactRepository`'s
own docstring already follows for its methods). Revisit at Batch-04.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class FactModel(Base):
    """ORM row shape for the `facts` table."""

    __tablename__ = "facts"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    content: Mapped[str] = mapped_column(String(500))
    topic: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"FactModel(id={self.id!r}, topic={self.topic!r})"
