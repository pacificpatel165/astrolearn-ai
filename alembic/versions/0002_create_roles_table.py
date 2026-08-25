"""create roles table

Revision ID: 0002
Revises: 0001
Create Date: 2026-08-10

Hand-written, matching infrastructure/persistence/models/role_model.py
column-for-column — same reasoning and same caveat as 0001's own
docstring (no live Postgres connection reachable from this session to
autogenerate against). Batch-39a: the real home for the Role catalog
`identity_model.py`'s docstring has been pointing to since Batch-07/09.
Does not touch the existing `identities` table or its `roles` JSON
column — see role_model.py's own docstring for why that stays as-is for
now.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_roles_name"), "roles", ["name"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_roles_name"), table_name="roles")
    op.drop_table("roles")
