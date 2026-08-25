"""create cached_quiz_questions and cached_flashcard_fronts tables

Revision ID: 0008
Revises: 0007
Create Date: 2026-08-14

Hand-written, matching infrastructure/persistence/models/
cached_quiz_question_model.py and cached_flashcard_front_model.py
column-for-column — same caveat as every prior migration. Assessment
Batch-05 (ADR-011 point 1): the real home for the two small memoization
caches `GenerateQuiz`/`GenerateFlashcards` check before calling the LLM.

`source_fact_id` is `String(36)`, not a foreign key into `facts.id` —
same "Assessment doesn't take a hard persistence dependency on
Knowledge's schema" boundary `flashcards.source_fact_id`'s own
migration already keeps. Both tables give it a *unique* index (not just
a plain index the way `quiz_attempts.learner_id`/`topic` are) — one
cached entry per Fact is a real invariant here, not just a common query
pattern, so the schema enforces it rather than trusting the application
layer alone.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cached_quiz_questions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_fact_id", sa.String(length=36), nullable=False),
        sa.Column("question", sa.String(length=500), nullable=False),
        sa.Column("distractors", sa.JSON(), nullable=False),
        sa.Column("cached_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_cached_quiz_questions_source_fact_id"),
        "cached_quiz_questions",
        ["source_fact_id"],
        unique=True,
    )

    op.create_table(
        "cached_flashcard_fronts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_fact_id", sa.String(length=36), nullable=False),
        sa.Column("front", sa.String(length=500), nullable=False),
        sa.Column("cached_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_cached_flashcard_fronts_source_fact_id"),
        "cached_flashcard_fronts",
        ["source_fact_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_cached_flashcard_fronts_source_fact_id"),
        table_name="cached_flashcard_fronts",
    )
    op.drop_table("cached_flashcard_fronts")

    op.drop_index(
        op.f("ix_cached_quiz_questions_source_fact_id"),
        table_name="cached_quiz_questions",
    )
    op.drop_table("cached_quiz_questions")
