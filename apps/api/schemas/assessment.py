"""Request/response schemas for Assessment (Quiz/Flashcard) endpoints —
Batch-03.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from apps.assessment.use_cases import (
        GenerateFlashcardsResult,
        GenerateQuizResult,
        SkippedFlashcardFact,
        SkippedQuizFact,
    )
    from domains.assessment.src.aggregates import Flashcard, Quiz
    from domains.assessment.src.entities import QuizQuestion


class GenerateForTopicRequestSchema(BaseModel):
    """HTTP request body shared by both `POST /assessments/quiz` and
    `POST /assessments/flashcards`.

    `min_length=1`/`ge=1` only — same cheap-early-rejection role
    `AddFactRequestSchema`'s own fields play; the real "does this topic
    have any Facts" question is answered by `ListFactsByTopic`, not
    here.

    `max_count` added Batch A (Prashant, 2026-08-13): the student
    chooses how many questions/flashcards to generate, up to however
    many Facts the topic actually has (over-requesting caps silently,
    see `GenerateQuizRequest`'s own docstring).
    """

    topic: str = Field(min_length=1)
    max_count: int = Field(ge=1)


class QuizQuestionResponseSchema(BaseModel):
    """HTTP response body representing one question within a Quiz."""

    id: str
    question: str
    correct_answer: str
    distractors: list[str]

    @classmethod
    def from_question(cls, question: "QuizQuestion") -> "QuizQuestionResponseSchema":
        """Build the response projection from a real QuizQuestion entity."""
        return cls(
            id=str(question.id),
            question=question.question,
            correct_answer=question.correct_answer,
            distractors=question.distractors,
        )


class QuizResponseSchema(BaseModel):
    """HTTP response body representing one Quiz."""

    id: str
    topic: str
    questions: list[QuizQuestionResponseSchema]
    created_at: datetime

    @classmethod
    def from_quiz(cls, quiz: "Quiz") -> "QuizResponseSchema":
        """Build the response projection from a real Quiz aggregate."""
        return cls(
            id=str(quiz.id),
            topic=quiz.topic,
            questions=[
                QuizQuestionResponseSchema.from_question(question)
                for question in quiz.questions
            ],
            created_at=quiz.created_at,
        )


class FlashcardResponseSchema(BaseModel):
    """HTTP response body representing one Flashcard."""

    id: str
    topic: str
    front: str
    back: str
    source_fact_id: str
    created_at: datetime

    @classmethod
    def from_flashcard(cls, flashcard: "Flashcard") -> "FlashcardResponseSchema":
        """Build the response projection from a real Flashcard aggregate."""
        return cls(
            id=str(flashcard.id),
            topic=flashcard.topic,
            front=flashcard.front,
            back=flashcard.back,
            source_fact_id=flashcard.source_fact_id,
            created_at=flashcard.created_at,
        )


class SkippedFactResponseSchema(BaseModel):
    """One Fact that couldn't be turned into a question/card, and why.

    Same shape and same reasoning as `SkippedFactEntrySchema` (Knowledge
    Batch-07): the caller needs to see what was skipped, not just a
    smaller-than-expected result.
    """

    fact_id: str
    content: str
    reason: str

    @classmethod
    def from_skipped_quiz_fact(
        cls, skipped: "SkippedQuizFact"
    ) -> "SkippedFactResponseSchema":
        """Build the response projection from a use-case-level
        SkippedQuizFact.
        """
        return cls(
            fact_id=skipped.fact_id, content=skipped.content, reason=skipped.reason
        )

    @classmethod
    def from_skipped_flashcard_fact(
        cls, skipped: "SkippedFlashcardFact"
    ) -> "SkippedFactResponseSchema":
        """Build the response projection from a use-case-level
        SkippedFlashcardFact.
        """
        return cls(
            fact_id=skipped.fact_id, content=skipped.content, reason=skipped.reason
        )


class GenerateQuizResponseSchema(BaseModel):
    """HTTP response body for `POST /assessments/quiz`.

    `cached_count`/`fallback_count` added Batch-05 (ADR-011 points 1-2)
    — same caller-visibility reasoning `available_count` (Batch A)
    already established: a GUI can tell a student "3 reused, 1
    auto-generated without AI" instead of the two looking identical.
    """

    quiz: QuizResponseSchema
    skipped: list[SkippedFactResponseSchema]
    available_count: int
    cached_count: int
    fallback_count: int

    @classmethod
    def from_result(cls, result: "GenerateQuizResult") -> "GenerateQuizResponseSchema":
        """Build the response projection from a use-case-level
        GenerateQuizResult.
        """
        return cls(
            quiz=QuizResponseSchema.from_quiz(result.quiz),
            skipped=[
                SkippedFactResponseSchema.from_skipped_quiz_fact(entry)
                for entry in result.skipped
            ],
            available_count=result.available_count,
            cached_count=result.cached_count,
            fallback_count=result.fallback_count,
        )


class GenerateFlashcardsResponseSchema(BaseModel):
    """HTTP response body for `POST /assessments/flashcards`. Same
    Batch-05 addition as `GenerateQuizResponseSchema` — see that
    schema's own docstring.
    """

    flashcards: list[FlashcardResponseSchema]
    skipped: list[SkippedFactResponseSchema]
    available_count: int
    cached_count: int
    fallback_count: int

    @classmethod
    def from_result(
        cls, result: "GenerateFlashcardsResult"
    ) -> "GenerateFlashcardsResponseSchema":
        """Build the response projection from a use-case-level
        GenerateFlashcardsResult.
        """
        return cls(
            flashcards=[
                FlashcardResponseSchema.from_flashcard(flashcard)
                for flashcard in result.flashcards
            ],
            skipped=[
                SkippedFactResponseSchema.from_skipped_flashcard_fact(entry)
                for entry in result.skipped
            ],
            available_count=result.available_count,
            cached_count=result.cached_count,
            fallback_count=result.fallback_count,
        )
