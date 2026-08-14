"""GetAllStudentsProgress Use Case — apps/analytics's Application layer.

Batch D: the Admin-facing counterpart to Batch C's `GetMyProgressByTopic`
— "Admin have access to Analytics Domain and see the progress" (Prashant,
2026-08-13), "entry of each student who attended the quiz... persistence
information how much he attended on each topic... accumulative based on
student commit/attended his quizzes" (Prashant, 2026-08-14). "Accumulative"
means the same thing Batch C's own rollup already means: every attempt
ever recorded for a (student, topic) pair is folded into one
attempted/passed/failed count, not just the most recent attempt.

The first use case in `apps/analytics` that reaches into another
domain's `apps/` layer — takes Identity's own `ListAllIdentities` use
case (constructor-injected, like every cross-domain dependency in this
codebase) to resolve each `learner_id` to a display email, the same
"depend on the other domain's use case, never its repository directly"
pattern `apps/assessment`'s `GenerateQuiz`/`GenerateFlashcards` already
established for Knowledge/AI Intelligence.
"""

from __future__ import annotations

from dataclasses import dataclass

from apps.identity.use_cases import ListAllIdentities
from domains.analytics.src.repositories import QuizAttemptRepository


@dataclass(frozen=True, slots=True)
class StudentTopicProgress:
    """One student's attempted/passed/failed rollup for one topic,
    accumulated across every attempt they've ever recorded for it.
    """

    learner_id: str
    student_email: str
    topic: str
    attempted: int
    passed: int
    failed: int


@dataclass(frozen=True, slots=True)
class GetAllStudentsProgressResult:
    """Output for the Get All Students Progress use case.

    One row per (student, topic) pair that has at least one recorded
    attempt — a flat list, not nested by student, since that's the
    simplest shape for an Admin-facing table (student and topic are
    both plain columns, sortable/filterable independently).
    """

    students: list[StudentTopicProgress]


class GetAllStudentsProgress:
    """Orchestrates Get All Students Progress — start to finish."""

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

    def execute(self) -> GetAllStudentsProgressResult:
        """Group every recorded QuizAttempt by (learner_id, topic),
        and attach each learner's email for display.

        A `learner_id` with no matching Identity (e.g. the identity was
        deleted after attempting a quiz — `DeleteIdentity` exists and
        `QuizAttempt.learner_id` is a plain opaque string, not a foreign
        key — see this domain's own `__init__.py`) falls back to the
        raw `learner_id` rather than raising; a stale email is still
        useful to an Admin, an unhandled exception isn't.
        """
        attempts = self._repository.find_all()

        counts_by_key: dict[tuple[str, str], list[int]] = {}
        # Insertion order preserved (dict, Python 3.7+) — same ordering
        # convention `GetMyProgressByTopic` already follows.
        for attempt in attempts:
            key = (attempt.learner_id, attempt.topic)
            counts = counts_by_key.setdefault(key, [0, 0])
            if attempt.passed:
                counts[0] += 1
            else:
                counts[1] += 1

        identities = self._list_all_identities.execute().identities
        email_by_learner_id = {
            str(identity.id): str(identity.email) for identity in identities
        }

        students = [
            StudentTopicProgress(
                learner_id=learner_id,
                student_email=email_by_learner_id.get(learner_id, learner_id),
                topic=topic,
                attempted=passed_count + failed_count,
                passed=passed_count,
                failed=failed_count,
            )
            for (learner_id, topic), (
                passed_count,
                failed_count,
            ) in counts_by_key.items()
        ]

        return GetAllStudentsProgressResult(students=students)
