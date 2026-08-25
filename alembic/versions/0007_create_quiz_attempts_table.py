"""create quiz_attempts table

Revision ID: 0007
Revises: 0006
Create Date: 2026-08-14

Hand-written, matching infrastructure/persistence/models/quiz_attempt_model.py
column-for-column — same caveat as every prior migration. Analytics
Batch B: the real home for QuizAttempts, replacing Batch-01's
in-memory-only fake.

`learner_id`/`quiz_id` are `String(36)`, not foreign keys into
`identities.id`/`quizzes.id` — Analytics doesn't take a hard persistence
dependency on Identity's or Assessment's schema, same boundary
`Flashcard.source_fact_id`'s own migration comment already keeps.
`learner_id` and `topic` are both indexed (the two columns this
domain's queries filter by today); `quiz_id` is not.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.String(length=36), nullable=False),
        sa.Column("quiz_id", sa.String(length=36), nullable=False),
        sa.Column("topic", sa.String(length=100), nullable=False),
        sa.Column("total_questions", sa.Integer(), nullable=False),
        sa.Column("correct_count", sa.Integer(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_quiz_attempts_learner_id"),
        "quiz_attempts",
        ["learner_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_quiz_attempts_topic"), "quiz_attempts", ["topic"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_quiz_attempts_topic"), table_name="quiz_attempts")
    op.drop_index(op.f("ix_quiz_attempts_learner_id"), table_name="quiz_attempts")
    op.drop_table("quiz_attempts")
