"""SQLAlchemy ORM model for Conversation — storage shape only.

Same separation `document_model.py`/`fact_model.py` already established:
this is a deliberately separate class from
`domains.conversation.src.aggregates.Conversation`, expressing storage
shape only, never business behavior. Nothing in `domains/` ever imports
this.

Conversation Batch-06 (ADR-012): the real home for Conversations,
replacing this same batch's own in-memory fake
`InMemoryConversationRepository`.

`learner_id` is a plain unconstrained string column, not a foreign key
— same cross-domain-boundary reasoning `quiz_attempts.learner_id`
already keeps (this domain has no dependency on Identity's own
persistence). `String(36)` — same UUID-string-length convention
`quiz_attempt_model.py`'s own `learner_id` column already uses. Not
indexed yet — no `find_by_learner_id` query exists in this batch, same
"add it when something asks for it" discipline `document_model.py`'s
own docstring follows for `status`.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class ConversationModel(Base):
    """ORM row shape for the `conversations` table."""

    __tablename__ = "conversations"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    learner_id: Mapped[str] = mapped_column(String(36))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"ConversationModel(id={self.id!r}, learner_id={self.learner_id!r})"
