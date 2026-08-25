"""create messages table

Revision ID: 0012
Revises: 0011
Create Date: 2026-08-25

Hand-written, matching infrastructure/persistence/models/message_model.py
column-for-column — same caveat as every prior migration. Conversation
Batch-06 (ADR-012): the real home for Messages, replacing this same
batch's own in-memory fake.

`conversation_id` is a real foreign key into `conversations.id`, ON
DELETE CASCADE — same reasoning `0010_create_chunks_table.py` gives for
`chunks.document_id` (both aggregates owned by the same domain).
Indexed for `find_by_conversation_id`.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("content", sa.String(length=5000), nullable=False),
        sa.Column("answer_source", sa.String(length=20), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["conversation_id"], ["conversations.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_messages_conversation_id"),
        "messages",
        ["conversation_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_messages_conversation_id"), table_name="messages")
    op.drop_table("messages")
