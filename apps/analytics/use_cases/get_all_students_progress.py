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

Session 3, Batch 14: pagination/sorting/filtering, confirmed via
AskUserQuestion (2026-08-26). The result shape changed from a flat list
of (student, topic) rows to a list of `StudentProgressGroup` — one
entry per student, each carrying all of that student's topic rollups —
because paging was confirmed to happen **by student, not by row**: a
student's topics must never be split across two pages, so a page has
to be sliced after grouping, not before. This also means the client-side
grouping the GUI (`analytics/+page.svelte`) used to do for its
expand/collapse table is now done here instead — the GUI just renders
what it's given.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from typing import Literal

from apps.identity.use_cases import ListAllIdentities
from domains.analytics.src.repositories import QuizAttemptRepository

_SortField = Literal["student_email", "total_attempted", "total_passed", "total_failed"]
_SortDirection = Literal["asc", "desc"]


@dataclass(frozen=True, slots=True)
class GetAllStudentsProgressRequest:
    """Input for the Get All Students Progress use case.

    Attributes:
        topic: If given, only rows for this exact topic are included —
            a student with no attempts in this topic is dropped
            entirely from the result, not shown with an empty
            `topics` list.
        student_email: If given, a case-insensitive substring match
            against each student's resolved email — lets an Admin jump
            to one learner without paging through everyone.
        sort_by: Which field orders the *students* (not their nested
            topic rows, which stay in the order they were recorded).
        sort_dir: "asc" or "desc".
        page: 1-indexed. A page past the end returns an empty
            `students` list, not an error — ordinary pagination UX.
        page_size: How many students (not rows) per page.
    """

    topic: str | None = None
    student_email: str | None = None
    sort_by: _SortField = "student_email"
    sort_dir: _SortDirection = "asc"
    page: int = 1
    page_size: int = 20


@dataclass(frozen=True, slots=True)
class StudentTopicRollup:
    """One topic's attempted/passed/failed rollup, nested under its
    student — same fields `StudentTopicProgress` (pre-Batch-14) used to
    carry flat, minus the now-redundant `learner_id`/`student_email`
    (those live on the enclosing `StudentProgressGroup` once).
    """

    topic: str
    attempted: int
    passed: int
    failed: int


@dataclass(frozen=True, slots=True)
class StudentProgressGroup:
    """One student's progress across every topic they've attempted,
    plus totals across all of them — the paging unit for this use case.
    """

    learner_id: str
    student_email: str
    topics: list[StudentTopicRollup]
    total_attempted: int
    total_passed: int
    total_failed: int


@dataclass(frozen=True, slots=True)
class GetAllStudentsProgressResult:
    """Output for the Get All Students Progress use case.

    `total_items`/`total_pages` count **students**, matching the
    paging unit — not the underlying (student, topic) row count.
    """

    students: list[StudentProgressGroup]
    page: int
    page_size: int
    total_items: int
    total_pages: int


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

    def execute(
        self, request: GetAllStudentsProgressRequest | None = None
    ) -> GetAllStudentsProgressResult:
        """Group every recorded QuizAttempt by (learner_id, topic),
        attach each learner's email, then filter/sort/page by student.

        A `learner_id` with no matching Identity (e.g. the identity was
        deleted after attempting a quiz — `DeleteIdentity` exists and
        `QuizAttempt.learner_id` is a plain opaque string, not a foreign
        key — see this domain's own `__init__.py`) falls back to the
        raw `learner_id` rather than raising; a stale email is still
        useful to an Admin, an unhandled exception isn't.
        """
        request = request or GetAllStudentsProgressRequest()
        attempts = self._repository.find_all()

        if request.topic is not None:
            attempts = [
                attempt for attempt in attempts if attempt.topic == request.topic
            ]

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

        topics_by_learner_id: dict[str, list[StudentTopicRollup]] = {}
        for (learner_id, topic), (passed_count, failed_count) in counts_by_key.items():
            topics_by_learner_id.setdefault(learner_id, []).append(
                StudentTopicRollup(
                    topic=topic,
                    attempted=passed_count + failed_count,
                    passed=passed_count,
                    failed=failed_count,
                )
            )

        groups = [
            StudentProgressGroup(
                learner_id=learner_id,
                student_email=email_by_learner_id.get(learner_id, learner_id),
                topics=topics,
                total_attempted=sum(topic.attempted for topic in topics),
                total_passed=sum(topic.passed for topic in topics),
                total_failed=sum(topic.failed for topic in topics),
            )
            for learner_id, topics in topics_by_learner_id.items()
        ]

        if request.student_email is not None:
            needle = request.student_email.lower()
            groups = [
                group for group in groups if needle in group.student_email.lower()
            ]

        def _sort_key(group: StudentProgressGroup) -> str | int:
            if request.sort_by == "student_email":
                return group.student_email.lower()
            return getattr(group, request.sort_by)

        groups.sort(key=_sort_key, reverse=(request.sort_dir == "desc"))

        total_items = len(groups)
        total_pages = ceil(total_items / request.page_size) if total_items else 0
        start = (request.page - 1) * request.page_size
        page_groups = groups[start : start + request.page_size]

        return GetAllStudentsProgressResult(
            students=page_groups,
            page=request.page,
            page_size=request.page_size,
            total_items=total_items,
            total_pages=total_pages,
        )
