"""create facts table

Revision ID: 0003
Revises: 0002
Create Date: 2026-08-11

Hand-written, matching infrastructure/persistence/models/fact_model.py
column-for-column — same reasoning and same caveat as 0001/0002's own
docstrings (no live Postgres connection reachable from this session to
autogenerate against). Knowledge Batch-02: the real home for Facts,
replacing Batch-01's in-memory fake. No index on `topic` — see
fact_model.py's own docstring for why that's deferred to Batch-04.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "facts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("content", sa.String(length=500), nullable=False),
        sa.Column("topic", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("facts")
