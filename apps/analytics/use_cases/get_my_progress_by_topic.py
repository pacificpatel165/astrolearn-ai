"""GetMyProgressByTopic Use Case — apps/analytics's Application layer.

Batch C: the Progress tab's read capability — "his progress report
should be displayed to him... failed/passed/total based on topics"
(Prashant, 2026-08-13/14). Groups a learner's own `QuizAttempt`s by
topic into attempted/passed/failed counts. Computed live off
`QuizAttemptRepository.find_by_learner` on every call — no caching
layer exists anywhere in this codebase, so reselecting the same topic
in the GUI always reflects whatever's been recorded since the last
call, satisfying Prashant's "refreshed if choose same topic" requirement
for free, without this use case having to do anything special for it.

`passed`/`failed` read off `QuizAttempt.passed` (Batch B's 80%
threshold) — this use case doesn't recompute or duplicate that rule.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.analytics.src.repositories import QuizAttemptRepository


@dataclass(frozen=True, slots=True)
class GetMyProgressByTopicRequest:
    """Input for the Get My Progress By Topic use case.

    Attributes:
        learner_id: Whose progress to summarize — supplied by the
            caller (the HTTP layer passes the calling identity's own
            id), never an arbitrary one.
        topic: If given, the result is scoped to just this topic (still
            returned as a one-item, or zero-item, `topics` list — same
            response shape either way, see `GetMyProgressByTopicResult`).
            `None` returns every topic the learner has attempted.
    """

    learner_id: str
    topic: str | None = None


@dataclass(frozen=True, slots=True)
class TopicProgress:
    """One topic's attempted/passed/failed rollup for a learner."""

    topic: str
    attempted: int
    passed: int
    failed: int


@dataclass(frozen=True, slots=True)
class GetMyProgressByTopicResult:
    """Output for the Get My Progress By Topic use case.

    `topics` is always a list, even when `request.topic` scoped the
    query to one topic — a uniform shape is simpler for the HTTP schema
    and the GUI to handle than two different response types depending
    on whether a topic filter was given.
    """

    topics: list[TopicProgress]


class GetMyProgressByTopic:
    """Orchestrates Get My Progress By Topic — start to finish."""

    def __init__(self, *, repository: QuizAttemptRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(
        self, request: GetMyProgressByTopicRequest
    ) -> GetMyProgressByTopicResult:
        """Group the learner's own QuizAttempts by topic.

        A learner's own attempt history is small enough that grouping
        in Python after one `find_by_learner` call is simpler than
        pushing the aggregation into the database — same "add the
        complexity when something asks for it" discipline this
        codebase's repositories already follow for query methods.
        """
        attempts = self._repository.find_by_learner(request.learner_id)

        if request.topic is not None:
            attempts = [
                attempt for attempt in attempts if attempt.topic == request.topic
            ]

        counts_by_topic: dict[str, list[int]] = {}
        # Insertion order preserved (dict, Python 3.7+) — topics appear
        # in the order the learner first attempted them, oldest first,
        # since `find_by_learner` itself returns oldest-`completed_at`
        # first.
        for attempt in attempts:
            counts = counts_by_topic.setdefault(attempt.topic, [0, 0])
            if attempt.passed:
                counts[0] += 1
            else:
                counts[1] += 1

        topics = [
            TopicProgress(
                topic=topic,
                attempted=passed_count + failed_count,
                passed=passed_count,
                failed=failed_count,
            )
            for topic, (passed_count, failed_count) in counts_by_topic.items()
        ]

        return GetMyProgressByTopicResult(topics=topics)
