"""SQLAlchemy ORM model for Message — storage shape only.

Same separation `chunk_model.py`/`conversation_model.py` already
established. Nothing in `domains/` ever imports this.

`conversation_id` is a real foreign key into `conversations.id`, ON
DELETE CASCADE — same reasoning `chunk_model.py`'s own docstring gives
for `chunks.document_id`: Conversation and Message are both owned by
this same domain, and a Message cannot structurally exist without its
Conversation, so Postgres enforcing that is free correctness with no
domain-boundary cost. Indexed — `find_by_conversation_id` is a real
query this batch needs.

`answer_source` is nullable — `None` for a LEARNER message, always set
for an ASSISTANT message (`Message.create()`'s own invariant, not
re-enforced at the schema level; same trust-the-domain-layer approach
every other aggregate invariant in this schema already takes).
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class MessageModel(Base):
    """ORM row shape for the `messages` table."""

    __tablename__ = "messages"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(String(5000))
    answer_source: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"MessageModel(id={self.id!r}, "
            f"conversation_id={self.conversation_id!r}, role={self.role!r})"
        )
