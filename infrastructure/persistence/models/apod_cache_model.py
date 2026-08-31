"""SQLAlchemy ORM model for ApodCache — storage shape only.

Integration Domain Batch 18. Same separation as every other model
here: deliberately separate from the domain's `CachedApod` (a plain
dataclass, not even a full aggregate — see that dataclass's own
docstring for why). Nothing in `domains/` ever imports this.

`entry_date` is unique and indexed, same reasoning
`CachedQuizQuestionModel.source_fact_id`'s own docstring gives — one
row per calendar date, enforced at the schema level so a race between
a lazy cache-miss fetch and an Admin's manual refresh can't insert two
rows for the same day. `title`/`explanation`/`image_url` bounds mirror
this project's existing convention of bounded `String` columns over
`Text` (`ChunkModel.content` is the longest precedent at 3000 chars) —
NASA's own APOD explanations run long some days, so 3000 leaves real
headroom rather than picking an arbitrary round number.
"""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import Date, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class ApodCacheModel(Base):
    """ORM row shape for the `apod_cache` table."""

    __tablename__ = "apod_cache"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    entry_date: Mapped[date] = mapped_column(Date, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(255))
    explanation: Mapped[str] = mapped_column(String(3000))
    image_url: Mapped[str] = mapped_column(String(1000))
    media_type: Mapped[str] = mapped_column(String(20))
    cached_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"ApodCacheModel(id={self.id!r}, entry_date={self.entry_date!r})"
