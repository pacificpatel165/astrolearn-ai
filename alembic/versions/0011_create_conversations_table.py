"""create conversations table

Revision ID: 0011
Revises: 0010
Create Date: 2026-08-25

Hand-written, matching
infrastructure/persistence/models/conversation_model.py column-for-column
— same caveat as every prior migration (no live Postgres connection
reachable from this session to autogenerate against). Conversation
Batch-06 (ADR-012): the real home for Conversations, replacing this
same batch's own in-memory fake. No index on `learner_id` — see
conversation_model.py's own docstring for why that's deferred until a
real query needs it.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "conversations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.String(length=36), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("conversations")
