"""ListAllQuizAttempts Use Case — apps/analytics's Application layer.

Analytics Batch-01's Admin-facing read capability: "Admin have access to
Analytics Domain and see the progress" (Prashant, 2026-08-13). Returns
every learner's attempts — access control (restricting this to Admin
callers) is an HTTP-layer concern, same as every other Admin-only
endpoint in this codebase (e.g. Identity's role management); this use
case itself has no notion of "who is allowed to call it."

Session 3, Batch 13: wired up to a real `GET /analytics/quiz-attempts`
endpoint for the first time — until now this use case existed at the
composition-root level only (see `apps/analytics/composition.py`'s own
docstring), with no HTTP path reaching it. Confirmed via AskUserQuestion
(2026-08-26) that the raw list should resolve each `learner_id` to a
display email, the same way Batch D's `GetAllStudentsProgress` already
does for its grouped rollup. The use case takes `ListAllIdentities` as
a second dependency, and returns a flattened `QuizAttemptRecord`
(attempt fields + `student_email`) instead of the raw `QuizAttempt`
aggregate.

Session 3, Batch 14: pagination/sorting/filtering, confirmed via
AskUserQuestion (2026-08-26) — same query-shape decisions as
`GetAllStudentsProgress`, but simpler here since each row already *is*
one paging unit (no grouping to worry about splitting across pages).
Default sort is `completed_at` descending — most-recent-first is the
natural default for a raw attempt log, unlike the students-progress
rollup's alphabetical-by-email default.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import ceil
from typing import Literal

from apps.identity.use_cases import ListAllIdentities
from domains.analytics.src.repositories import QuizAttemptRepository

_SortField = Literal["completed_at", "student_email", "topic", "score_percentage"]
_SortDirection = Literal["asc", "desc"]


@dataclass(frozen=True, slots=True)
class ListAllQuizAttemptsRequest:
    """Input for the List All Quiz Attempts use case.

    Attributes:
        topic: If given, only attempts for this exact topic are included.
        student_email: If given, a case-insensitive substring match
            against each attempt's resolved student email.
        passed: If given, only attempts whose `passed` flag matches.
        sort_by: Which field orders the attempts.
        sort_dir: "asc" or "desc".
        page: 1-indexed. A page past the end returns an empty
            `attempts` list, not an error.
        page_size: How many attempts per page.
    """

    topic: str | None = None
    student_email: str | None = None
    passed: bool | None = None
    sort_by: _SortField = "completed_at"
    sort_dir: _SortDirection = "desc"
    page: int = 1
    page_size: int = 20


@dataclass(frozen=True, slots=True)
class QuizAttemptRecord:
    """One recorded QuizAttempt, flattened for display, with the
    learner's display email attached — same "attach an email, don't
    make the caller resolve it" shape `StudentTopicRollup`'s enclosing
    `StudentProgressGroup` already establishes for the grouped rollup.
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


@dataclass(frozen=True, slots=True)
class ListAllQuizAttemptsResult:
    """Output for the List All Quiz Attempts use case."""

    attempts: list[QuizAttemptRecord]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class ListAllQuizAttempts:
    """Orchestrates List All Quiz Attempts — start to finish."""

    def __init__(
        self,
        *,
        repository: QuizAttemptRepository,
        list_all_identities: ListAllIdentities,
    ) -> None:
        """Initialize with the port and cross-domain use case this
        use case depends on.
        """
        self._repository = repository
        self._list_all_identities = list_all_identities

    def execute(
        self, request: ListAllQuizAttemptsRequest | None = None
    ) -> ListAllQuizAttemptsResult:
        """Return every QuizAttempt across every learner, each with its
        learner's display email attached, filtered/sorted/paged.

        Same fallback `GetAllStudentsProgress` uses for a `learner_id`
        with no matching Identity (e.g. deleted after the attempt was
        recorded): fall back to the raw `learner_id` rather than
        raising — a stale email is still useful to an Admin, an
        unhandled exception isn't.
        """
        request = request or ListAllQuizAttemptsRequest()
        attempts = self._repository.find_all()

        identities = self._list_all_identities.execute().identities
        email_by_learner_id = {
            str(identity.id): str(identity.email) for identity in identities
        }

        records = [
            QuizAttemptRecord(
                id=str(attempt.id),
                learner_id=attempt.learner_id,
                student_email=email_by_learner_id.get(
                    attempt.learner_id, attempt.learner_id
                ),
                quiz_id=attempt.quiz_id,
                topic=attempt.topic,
                total_questions=attempt.total_questions,
                correct_count=attempt.correct_count,
                score_percentage=attempt.score_percentage,
                passed=attempt.passed,
                completed_at=attempt.completed_at,
            )
            for attempt in attempts
        ]

        if request.topic is not None:
            records = [record for record in records if record.topic == request.topic]
        if request.passed is not None:
            records = [record for record in records if record.passed == request.passed]
        if request.student_email is not None:
            needle = request.student_email.lower()
            records = [
                record for record in records if needle in record.student_email.lower()
            ]

        def _sort_key(record: QuizAttemptRecord) -> str | float | datetime:
            if request.sort_by == "student_email":
                return record.student_email.lower()
            if request.sort_by == "topic":
                return record.topic.lower()
            return getattr(record, request.sort_by)

        records.sort(key=_sort_key, reverse=(request.sort_dir == "desc"))

        total_items = len(records)
        total_pages = ceil(total_items / request.page_size) if total_items else 0
        start = (request.page - 1) * request.page_size
        page_records = records[start : start + request.page_size]

        return ListAllQuizAttemptsResult(
            attempts=page_records,
            page=request.page,
            page_size=request.page_size,
            total_items=total_items,
            total_pages=total_pages,
        )
