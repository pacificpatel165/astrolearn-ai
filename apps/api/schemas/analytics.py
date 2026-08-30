"""Request/response schemas for Analytics (QuizAttempt) endpoints —
Batch B, Batch C's progress rollup, Batch D's Admin overview, and
Session 3 Batch 13's raw attempt-list endpoint.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from apps.analytics.use_cases import (
        GetAllStudentsProgressResult,
        GetMyProgressByTopicResult,
        ListAllQuizAttemptsResult,
        QuizAttemptRecord,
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
    def from_attempt(cls, attempt: QuizAttempt) -> QuizAttemptResponseSchema:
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


class QuizAttemptRecordResponseSchema(BaseModel):
    """HTTP response body representing one QuizAttempt, with the
    learner's display email attached — used by the raw, ungrouped
    `GET /analytics/quiz-attempts` list (Batch 13), as opposed to
    `QuizAttemptResponseSchema`, which has no `learner_id`/
    `student_email` since it's only ever returned for the calling
    identity's own attempt.
    """

    id: str
    learner_id: str
    student_email: str
    quiz_id: str
    topic: str
    total_questions: int
    correct_count: int
    score_percentage: float
    passed: bool
    completed_at: datetime

    @classmethod
    def from_record(cls, record: QuizAttemptRecord) -> QuizAttemptRecordResponseSchema:
        """Build the response projection from a use-case-level QuizAttemptRecord."""
        return cls(
            id=record.id,
            learner_id=record.learner_id,
            student_email=record.student_email,
            quiz_id=record.quiz_id,
            topic=record.topic,
            total_questions=record.total_questions,
            correct_count=record.correct_count,
            score_percentage=record.score_percentage,
            passed=record.passed,
            completed_at=record.completed_at,
        )


class AllQuizAttemptsResponseSchema(BaseModel):
    """HTTP response body for `GET /analytics/quiz-attempts`."""

    attempts: list[QuizAttemptRecordResponseSchema]

    @classmethod
    def from_result(
        cls, result: ListAllQuizAttemptsResult
    ) -> AllQuizAttemptsResponseSchema:
        """Build the response projection from a use-case-level
        ListAllQuizAttemptsResult.
        """
        return cls(
            attempts=[
                QuizAttemptRecordResponseSchema.from_record(record)
                for record in result.attempts
            ]
        )


class TopicProgressResponseSchema(BaseModel):
    """HTTP response body representing one topic's progress rollup."""

    topic: str
    attempted: int
    passed: int
    failed: int

    @classmethod
    def from_topic_progress(
        cls, topic_progress: TopicProgress
    ) -> TopicProgressResponseSchema:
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
        cls, result: GetMyProgressByTopicResult
    ) -> MyProgressResponseSchema:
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
        cls, row: StudentTopicProgress
    ) -> StudentTopicProgressResponseSchema:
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
        cls, result: GetAllStudentsProgressResult
    ) -> AllStudentsProgressResponseSchema:
        """Build the response projection from a use-case-level
        GetAllStudentsProgressResult.
        """
        return cls(
            students=[
                StudentTopicProgressResponseSchema.from_student_topic_progress(row)
                for row in result.students
            ]
        )
