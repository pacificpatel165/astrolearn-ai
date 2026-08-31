"""create apod_cache table

Revision ID: 0014
Revises: 0013
Create Date: 2026-08-30

Hand-written, matching infrastructure/persistence/models/apod_cache_model.py
column-for-column — same caveat as every prior migration. Integration
Domain Batch 18: the daily cache for NASA's Astronomy Picture of the
Day, one row per calendar date (`entry_date` unique + indexed).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "apod_cache",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("explanation", sa.String(length=3000), nullable=False),
        sa.Column("image_url", sa.String(length=1000), nullable=False),
        sa.Column("media_type", sa.String(length=20), nullable=False),
        sa.Column("cached_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_apod_cache_entry_date"),
        "apod_cache",
        ["entry_date"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_apod_cache_entry_date"), table_name="apod_cache")
    op.drop_table("apod_cache")
