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
        GetTopicPassRatesResult,
        ListAllQuizAttemptsResult,
        QuizAttemptRecord,
        StudentProgressGroup,
        StudentTopicRollup,
        TopicPassRate,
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
    """HTTP response body for `GET /analytics/quiz-attempts`.

    `page`/`page_size`/`total_items`/`total_pages` added in Session 3
    Batch 14 — `total_items` counts attempts (rows), matching this
    endpoint's paging unit (unlike `students-progress`, which pages by
    student).
    """

    attempts: list[QuizAttemptRecordResponseSchema]
    page: int
    page_size: int
    total_items: int
    total_pages: int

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
            ],
            page=result.page,
            page_size=result.page_size,
            total_items=result.total_items,
            total_pages=result.total_pages,
        )


class TopicPassRateResponseSchema(BaseModel):
    """HTTP response body representing one topic's pass rate, across
    every student — the data behind the Admin Analytics page's chart
    (Session 3 Batch 15).
    """

    topic: str
    attempted: int
    passed: int
    failed: int
    pass_rate: float

    @classmethod
    def from_topic_pass_rate(cls, row: TopicPassRate) -> TopicPassRateResponseSchema:
        """Build the response projection from a use-case-level TopicPassRate."""
        return cls(
            topic=row.topic,
            attempted=row.attempted,
            passed=row.passed,
            failed=row.failed,
            pass_rate=row.pass_rate,
        )


class TopicPassRatesResponseSchema(BaseModel):
    """HTTP response body for `GET /analytics/topic-pass-rates`.

    Unpaginated, unlike the other two Admin reads — see
    `GetTopicPassRates`'s own docstring for why the number of topics
    doesn't need paging the way students/attempts do.
    """

    topics: list[TopicPassRateResponseSchema]

    @classmethod
    def from_result(
        cls, result: GetTopicPassRatesResult
    ) -> TopicPassRatesResponseSchema:
        """Build the response projection from a use-case-level
        GetTopicPassRatesResult.
        """
        return cls(
            topics=[
                TopicPassRateResponseSchema.from_topic_pass_rate(row)
                for row in result.topics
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


class StudentTopicRollupResponseSchema(BaseModel):
    """HTTP response body representing one topic's rollup, nested under
    its student — see `StudentTopicRollup`'s own docstring for why
    `learner_id`/`student_email` don't repeat here.
    """

    topic: str
    attempted: int
    passed: int
    failed: int

    @classmethod
    def from_topic_rollup(
        cls, rollup: StudentTopicRollup
    ) -> StudentTopicRollupResponseSchema:
        """Build the response projection from a use-case-level StudentTopicRollup."""
        return cls(
            topic=rollup.topic,
            attempted=rollup.attempted,
            passed=rollup.passed,
            failed=rollup.failed,
        )


class StudentProgressGroupResponseSchema(BaseModel):
    """HTTP response body representing one student's progress across
    every topic they've attempted — the paging unit for
    `GET /analytics/students-progress` since Session 3 Batch 14 (see
    `StudentProgressGroup`'s own docstring for why paging happens by
    student, not by row).
    """

    learner_id: str
    student_email: str
    topics: list[StudentTopicRollupResponseSchema]
    total_attempted: int
    total_passed: int
    total_failed: int

    @classmethod
    def from_group(
        cls, group: StudentProgressGroup
    ) -> StudentProgressGroupResponseSchema:
        """Build the response projection from a use-case-level StudentProgressGroup."""
        return cls(
            learner_id=group.learner_id,
            student_email=group.student_email,
            topics=[
                StudentTopicRollupResponseSchema.from_topic_rollup(topic)
                for topic in group.topics
            ],
            total_attempted=group.total_attempted,
            total_passed=group.total_passed,
            total_failed=group.total_failed,
        )


class AllStudentsProgressResponseSchema(BaseModel):
    """HTTP response body for `GET /analytics/students-progress`.

    `total_items`/`total_pages` count students, not (student, topic)
    rows — matching this endpoint's paging unit since Batch 14.
    """

    students: list[StudentProgressGroupResponseSchema]
    page: int
    page_size: int
    total_items: int
    total_pages: int

    @classmethod
    def from_result(
        cls, result: GetAllStudentsProgressResult
    ) -> AllStudentsProgressResponseSchema:
        """Build the response projection from a use-case-level
        GetAllStudentsProgressResult.
        """
        return cls(
            students=[
                StudentProgressGroupResponseSchema.from_group(group)
                for group in result.students
            ],
            page=result.page,
            page_size=result.page_size,
            total_items=result.total_items,
            total_pages=result.total_pages,
        )
