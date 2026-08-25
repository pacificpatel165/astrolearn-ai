"""create chunks table

Revision ID: 0010
Revises: 0009
Create Date: 2026-08-24

Hand-written, matching infrastructure/persistence/models/chunk_model.py
column-for-column — same caveat as every prior migration. Knowledge
Batch-02 (ADR-013): the real home for Chunks, replacing Batch-01's
in-memory fake.

`document_id` is a real foreign key into `documents.id`, ON DELETE
CASCADE — the first same-domain FK in this schema (every prior
reference column, e.g. `flashcards.source_fact_id`, is a plain
unconstrained column, deliberately, since those cross domain
boundaries; this one doesn't). Confirmed via AskUserQuestion before
building, 2026-08-24. Indexed for `find_by_document_id`.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "chunks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=False),
        sa.Column("content", sa.String(length=3000), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_chunks_document_id"), "chunks", ["document_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_chunks_document_id"), table_name="chunks")
    op.drop_table("chunks")
