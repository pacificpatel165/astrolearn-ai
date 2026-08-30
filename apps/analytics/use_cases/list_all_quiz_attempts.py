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
does for its grouped rollup — an Admin-facing attempt table is more
useful with an email than an opaque id, and it keeps the two Admin
Analytics reads consistent with each other. This is the one behavior
change in this batch: the use case now takes `ListAllIdentities` as a
second dependency, and returns a flattened `QuizAttemptRecord` (attempt
fields + `student_email`) instead of the raw `QuizAttempt` aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from apps.identity.use_cases import ListAllIdentities
from domains.analytics.src.repositories import QuizAttemptRepository


@dataclass(frozen=True, slots=True)
class QuizAttemptRecord:
    """One recorded QuizAttempt, flattened for display, with the
    learner's display email attached — same "attach an email, don't
    make the caller resolve it" shape `StudentTopicProgress` already
    established for the grouped rollup.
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

    def execute(self) -> ListAllQuizAttemptsResult:
        """Return every QuizAttempt across every learner, each with its
        learner's display email attached.

        Same fallback `GetAllStudentsProgress` uses for a `learner_id`
        with no matching Identity (e.g. deleted after the attempt was
        recorded): fall back to the raw `learner_id` rather than
        raising — a stale email is still useful to an Admin, an
        unhandled exception isn't.
        """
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

        return ListAllQuizAttemptsResult(attempts=records)
