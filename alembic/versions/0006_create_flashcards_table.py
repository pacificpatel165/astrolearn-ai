"""create flashcards table

Revision ID: 0006
Revises: 0005
Create Date: 2026-08-13

Hand-written, matching infrastructure/persistence/models/flashcard_model.py
column-for-column — same caveat as every prior migration. Assessment
Batch-02, alongside migration 0005. `source_fact_id` is `String(36)`,
not a foreign key into `facts.id` — Assessment doesn't take a hard
persistence dependency on Knowledge's schema (same boundary
`Flashcard.source_fact_id: str`'s own docstring already keeps at the
domain layer); it's carried as an opaque reference, not enforced
referentially.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "flashcards",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("topic", sa.String(length=100), nullable=False),
        sa.Column("front", sa.String(length=500), nullable=False),
        sa.Column("back", sa.String(length=500), nullable=False),
        sa.Column("source_fact_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_flashcards_topic"), "flashcards", ["topic"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_flashcards_topic"), table_name="flashcards")
    op.drop_table("flashcards")
