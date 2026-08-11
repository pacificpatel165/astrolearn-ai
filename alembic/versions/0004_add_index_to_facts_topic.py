"""add index to facts.topic

Revision ID: 0004
Revises: 0003
Create Date: 2026-08-11

Hand-written, matching infrastructure/persistence/models/fact_model.py's
`topic: Mapped[str] = mapped_column(String(100), index=True)` — same
no-live-connection-to-autogenerate-against caveat as every prior
migration. Knowledge Batch-04: the index deliberately left out of
migration 0003 (nothing queried by topic yet), added now, in the same
batch that introduces `find_by_topic`/`GET /facts?topic=`/`GET /topics`
and actually needs it. Not unique — many Facts share one Topic, by
design.
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(op.f("ix_facts_topic"), "facts", ["topic"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_facts_topic"), table_name="facts")
