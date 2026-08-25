"""create documents table

Revision ID: 0009
Revises: 0008
Create Date: 2026-08-24

Hand-written, matching infrastructure/persistence/models/document_model.py
column-for-column — same caveat as every prior migration (no live
Postgres connection reachable from this session to autogenerate
against). Knowledge Batch-02 (ADR-013): the real home for Documents,
replacing Batch-01's in-memory fake. No index on `status` — see
document_model.py's own docstring for why that's deferred until a real
query needs it.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_format", sa.String(length=10), nullable=False),
        sa.Column("object_key", sa.String(length=500), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.String(length=1000), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("documents")
