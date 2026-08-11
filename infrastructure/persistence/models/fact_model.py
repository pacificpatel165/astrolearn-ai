"""SQLAlchemy ORM model for Fact — storage shape only.

Same separation `identity_model.py`/`role_model.py` already established:
this is a deliberately separate class from
`domains.knowledge.src.aggregates.Fact`, expressing storage shape only,
never business behavior. Nothing in `domains/` ever imports this.

Knowledge Batch-02: the real home for Facts, replacing the in-memory
fake `InMemoryFactRepository` Batch-01 deliberately used while the
Fact/Topic design was still settling.

**`topic` is indexed as of Batch-04** — deliberately *not* added in
Batch-02, when nothing queried by topic yet (see migration `0003`'s own
docstring); added now, in the same batch that introduces
`find_by_topic`/`find_all_topics` and actually needs it (migration
`0004`), same "add it when something asks for it" discipline
`FactRepository`'s own docstring follows for its methods.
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
    topic: Mapped[str] = mapped_column(String(100), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"FactModel(id={self.id!r}, topic={self.topic!r})"
