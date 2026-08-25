"""create quizzes table

Revision ID: 0005
Revises: 0004
Create Date: 2026-08-13

Hand-written, matching infrastructure/persistence/models/quiz_model.py
column-for-column — same no-live-connection-to-autogenerate-against
caveat as every prior migration. Assessment Batch-02: the real home for
Quizzes, replacing Batch-01's in-memory fake. `topic` indexed from the
start (unlike facts.topic, which waited for Batch-04) — Assessment
already knows it needs topic-scoped queries down the line (e.g. a
future "list my quizzes for this topic" view), and JSON columns can't
be efficiently indexed the way a normalized table's FK could, so the
one column that *can* be indexed cheaply is added now rather than
deferred and forgotten.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "quizzes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("topic", sa.String(length=100), nullable=False),
        sa.Column("questions", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_quizzes_topic"), "quizzes", ["topic"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_quizzes_topic"), table_name="quizzes")
    op.drop_table("quizzes")
