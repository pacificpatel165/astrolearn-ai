"""add display_name to identities

Revision ID: 0013
Revises: 0012
Create Date: 2026-08-30

Session 3, Batch 16: `identities` gains a `display_name` column, matching
`IdentityModel.display_name` (String(100), not nullable).

Three-step upgrade because existing rows have no display name to draw
from: (1) add the column nullable so the ALTER doesn't fail against rows
that already exist, (2) backfill every NULL from the email's local part
(the bit before "@") via Postgres's `split_part`, so pre-existing
identities get *some* real display name rather than an empty string,
(3) tighten the column to NOT NULL now that every row has a value. A
single-step "add NOT NULL with a hardcoded default" would have worked
too, but would have given every pre-existing identity the exact same
literal string instead of something derived from their own email.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "identities",
        sa.Column("display_name", sa.String(length=100), nullable=True),
    )
    op.execute(
        "UPDATE identities SET display_name = split_part(email, '@', 1) "
        "WHERE display_name IS NULL"
    )
    op.alter_column("identities", "display_name", nullable=False)


def downgrade() -> None:
    op.drop_column("identities", "display_name")
