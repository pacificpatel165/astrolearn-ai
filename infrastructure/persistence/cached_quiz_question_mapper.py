"""Mapping between the CachedQuizQuestion aggregate and its ORM row
shape. Same one-file-knows-both-shapes convention `quiz_attempt_mapper.py`
established.
"""

from __future__ import annotations

from domains.assessment.src.aggregates.cached_quiz_question import CachedQuizQuestion
from domains.assessment.src.value_objects import CachedQuizQuestionId

from .models.cached_quiz_question_model import CachedQuizQuestionModel


def to_model(cached_question: CachedQuizQuestion) -> CachedQuizQuestionModel:
    """Build a brand-new ORM row from a CachedQuizQuestion (for inserts)."""
    return CachedQuizQuestionModel(
        id=cached_question.id.value,
        source_fact_id=cached_question.source_fact_id,
        question=cached_question.question,
        distractors=cached_question.distractors,
        cached_at=cached_question.cached_at,
    )


def to_domain(model: CachedQuizQuestionModel) -> CachedQuizQuestion:
    """Reconstruct a CachedQuizQuestion from an ORM row.

    Uses `CachedQuizQuestion.__init__` directly, not `.create()` — same
    "reconstructing something that already exists must not re-run
    creation logic" reasoning every other mapper in this codebase
    follows (there's no domain event here to avoid re-firing, but the
    convention is kept for consistency).
    """
    return CachedQuizQuestion(
        id=CachedQuizQuestionId(model.id),
        source_fact_id=model.source_fact_id,
        question=model.question,
        distractors=model.distractors,
        cached_at=model.cached_at,
    )
