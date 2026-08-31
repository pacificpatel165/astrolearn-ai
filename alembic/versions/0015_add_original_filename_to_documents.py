"""add original_filename to documents

Revision ID: 0015
Revises: 0014
Create Date: 2026-08-31

Batch 21 (Knowledge Domain): the Admin Documents GUI falls back to
showing a Document's raw UUID for TEXT/PDF uploads, since `title` is
best-effort extracted metadata and is genuinely `None` for plain text
and many PDFs. `original_filename` — the filename the uploader's
browser actually sent — gives those rows a human-readable label
instead, without inventing a fake extracted title.

Nullable, with no backfill: Documents uploaded before this column
existed never had their original filename captured anywhere, so there
is no real value to backfill it with (unlike migration 0013's
`display_name`, which could derive a placeholder from `email`). Those
existing rows simply keep `original_filename = NULL` and the GUI keeps
falling back to their id, exactly as it does today — only new uploads
benefit going forward.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column("original_filename", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("documents", "original_filename")
