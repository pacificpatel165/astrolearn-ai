"""Mapping between the QuizAttempt aggregate and its ORM row shape.

Same one-file-knows-both-shapes convention `quiz_mapper.py`/
`fact_mapper.py` established: `SqlAlchemyQuizAttemptRepository` only
orchestrates (query, translate exceptions, commit), never maps.
"""

from __future__ import annotations

from domains.analytics.src.aggregates.quiz_attempt import QuizAttempt
from domains.analytics.src.value_objects import QuizAttemptId

from .models.quiz_attempt_model import QuizAttemptModel


def to_model(attempt: QuizAttempt) -> QuizAttemptModel:
    """Build a brand-new ORM row from a QuizAttempt aggregate (for inserts)."""
    return QuizAttemptModel(
        id=attempt.id.value,
        learner_id=attempt.learner_id,
        quiz_id=attempt.quiz_id,
        topic=attempt.topic,
        total_questions=attempt.total_questions,
        correct_count=attempt.correct_count,
        completed_at=attempt.completed_at,
    )


def to_domain(model: QuizAttemptModel) -> QuizAttempt:
    """Reconstruct a QuizAttempt aggregate from an ORM row.

    Uses `QuizAttempt.__init__` directly, not `QuizAttempt.create()` —
    reconstructing an attempt that already exists must never re-fire
    `QuizAttemptRecorded`, same reasoning `Quiz`'s own `to_domain`
    docstring gives.
    """
    return QuizAttempt(
        id=QuizAttemptId(model.id),
        learner_id=model.learner_id,
        quiz_id=model.quiz_id,
        topic=model.topic,
        total_questions=model.total_questions,
        correct_count=model.correct_count,
        completed_at=model.completed_at,
    )
