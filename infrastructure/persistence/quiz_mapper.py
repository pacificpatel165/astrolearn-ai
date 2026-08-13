"""Mapping between the Quiz aggregate and its ORM row shape.

Same one-file-knows-both-shapes convention `fact_mapper.py`/
`identity_mapper.py` established: `SqlAlchemyQuizRepository` only
orchestrates (query, translate exceptions, commit), never maps.

`_questions_to_json`/`_questions_from_json` are this module's answer to
`quiz_model.py`'s embedded-JSON design — same shape `identity_mapper.py`'s
`_roles_to_json`/`_roles_from_json` already established for `Identity.roles`.
"""

from __future__ import annotations

from typing import Any

from domains.assessment.src.aggregates.quiz import Quiz
from domains.assessment.src.entities import QuizQuestion
from domains.assessment.src.value_objects import QuizId, QuizQuestionId

from .models.quiz_model import QuizModel


def to_model(quiz: Quiz) -> QuizModel:
    """Build a brand-new ORM row from a Quiz aggregate (for inserts)."""
    return QuizModel(
        id=quiz.id.value,
        topic=quiz.topic,
        questions=_questions_to_json(quiz.questions),
        created_at=quiz.created_at,
    )


def to_domain(model: QuizModel) -> Quiz:
    """Reconstruct a Quiz aggregate from an ORM row.

    Uses `Quiz.__init__` directly, not `Quiz.create()` — reconstructing
    a Quiz that already exists must never re-fire `QuizGenerated`, same
    reasoning `Fact.__init__`'s own docstring gives.
    """
    return Quiz(
        id=QuizId(model.id),
        topic=model.topic,
        questions=_questions_from_json(model.questions),
        created_at=model.created_at,
    )


def _questions_to_json(questions: list[QuizQuestion]) -> list[dict[str, Any]]:
    """Flatten a Quiz's questions into the JSON snapshot this model stores."""
    return [
        {
            "id": str(question.id),
            "question": question.question,
            "correct_answer": question.correct_answer,
            "distractors": question.distractors,
            "source_fact_id": question.source_fact_id,
        }
        for question in questions
    ]


def _questions_from_json(raw_questions: list[dict[str, Any]]) -> list[QuizQuestion]:
    """Rebuild QuizQuestion entities from the JSON snapshot."""
    return [
        QuizQuestion(
            id=QuizQuestionId.from_string(raw["id"]),
            question=raw["question"],
            correct_answer=raw["correct_answer"],
            distractors=raw["distractors"],
            source_fact_id=raw["source_fact_id"],
        )
        for raw in raw_questions
    ]
