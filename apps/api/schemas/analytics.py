"""Request/response schemas for Analytics (QuizAttempt) endpoints —
Batch B, Batch C's progress rollup, and Batch D's Admin overview.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from apps.analytics.use_cases import (
        GetAllStudentsProgressResult,
        GetMyProgressByTopicResult,
        StudentTopicProgress,
        TopicProgress,
    )
    from domains.analytics.src.aggregates import QuizAttempt


class RecordQuizAttemptRequestSchema(BaseModel):
    """HTTP request body for `POST /analytics/quiz-attempts`.

    Deliberately has no `learner_id` field — the recording learner is
    always `get_current_identity`'s own resolved Identity, never a
    client-supplied value. A request body that let the caller name an
    arbitrary learner would let any authenticated student record an
    attempt as someone else; same trust boundary every other
    authenticated endpoint in this codebase keeps (the caller is always
    who their token says they are, never who they claim in the body).

    `total_questions`/`correct_count` are trusted as given — this
    endpoint doesn't re-grade anything, the same "the GUI already knows
    the score from running the interactive quiz client-side" reasoning
    `RecordQuizAttempt`'s own docstring gives.
    """

    quiz_id: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    total_questions: int = Field(ge=1)
    correct_count: int = Field(ge=0)


class QuizAttemptResponseSchema(BaseModel):
    """HTTP response body representing one QuizAttempt."""

    id: str
    quiz_id: str
    topic: str
    total_questions: int
    correct_count: int
    score_percentage: float
    passed: bool
    completed_at: datetime

    @classmethod
    def from_attempt(cls, attempt: "QuizAttempt") -> "QuizAttemptResponseSchema":
        """Build the response projection from a real QuizAttempt aggregate."""
        return cls(
            id=str(attempt.id),
            quiz_id=attempt.quiz_id,
            topic=attempt.topic,
            total_questions=attempt.total_questions,
            correct_count=attempt.correct_count,
            score_percentage=attempt.score_percentage,
            passed=attempt.passed,
            completed_at=attempt.completed_at,
        )


class TopicProgressResponseSchema(BaseModel):
    """HTTP response body representing one topic's progress rollup."""

    topic: str
    attempted: int
    passed: int
    failed: int

    @classmethod
    def from_topic_progress(
        cls, topic_progress: "TopicProgress"
    ) -> "TopicProgressResponseSchema":
        """Build the response projection from a use-case-level TopicProgress."""
        return cls(
            topic=topic_progress.topic,
            attempted=topic_progress.attempted,
            passed=topic_progress.passed,
            failed=topic_progress.failed,
        )


class MyProgressResponseSchema(BaseModel):
    """HTTP response body for `GET /analytics/quiz-attempts/me/progress`."""

    topics: list[TopicProgressResponseSchema]

    @classmethod
    def from_result(
        cls, result: "GetMyProgressByTopicResult"
    ) -> "MyProgressResponseSchema":
        """Build the response projection from a use-case-level
        GetMyProgressByTopicResult.
        """
        return cls(
            topics=[
                TopicProgressResponseSchema.from_topic_progress(topic_progress)
                for topic_progress in result.topics
            ]
        )


class StudentTopicProgressResponseSchema(BaseModel):
    """HTTP response body representing one (student, topic) progress row."""

    learner_id: str
    student_email: str
    topic: str
    attempted: int
    passed: int
    failed: int

    @classmethod
    def from_student_topic_progress(
        cls, row: "StudentTopicProgress"
    ) -> "StudentTopicProgressResponseSchema":
        """Build the response projection from a use-case-level StudentTopicProgress."""
        return cls(
            learner_id=row.learner_id,
            student_email=row.student_email,
            topic=row.topic,
            attempted=row.attempted,
            passed=row.passed,
            failed=row.failed,
        )


class AllStudentsProgressResponseSchema(BaseModel):
    """HTTP response body for `GET /analytics/students-progress`."""

    students: list[StudentTopicProgressResponseSchema]

    @classmethod
    def from_result(
        cls, result: "GetAllStudentsProgressResult"
    ) -> "AllStudentsProgressResponseSchema":
        """Build the response projection from a use-case-level
        GetAllStudentsProgressResult.
        """
        return cls(
            students=[
                StudentTopicProgressResponseSchema.from_student_topic_progress(row)
                for row in result.students
            ]
        )
