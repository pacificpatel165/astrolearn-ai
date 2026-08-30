"""GetTopicPassRates Use Case — apps/analytics's Application layer.

Session 3, Batch 15: the data behind the Admin Analytics page's chart
— "which topics are students struggling with?" — confirmed via
AskUserQuestion (2026-08-26) as the most actionable single visual for
an Admin, over per-student attempt counts or a single overall
pass/fail split.

Deliberately **not** built as a variant of `GetAllStudentsProgress`:
this aggregates across every student, by topic alone, with no learner
identity involved at all — no `learner_id`, no email, nothing to
resolve. That makes this the simplest read in this domain: no
cross-domain dependency, no pagination (the number of distinct topics
is small and bounded by how many exist in Knowledge, unlike the number
of students or attempts, which is why `GetAllStudentsProgress`/
`ListAllQuizAttempts` page and this doesn't).
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.analytics.src.repositories import QuizAttemptRepository


@dataclass(frozen=True, slots=True)
class TopicPassRate:
    """One topic's attempted/passed/failed rollup across every student,
    plus the derived pass rate as a percentage (0-100).
    """

    topic: str
    attempted: int
    passed: int
    failed: int
    pass_rate: float


@dataclass(frozen=True, slots=True)
class GetTopicPassRatesResult:
    """Output for the Get Topic Pass Rates use case.

    One entry per topic with at least one recorded attempt — a topic
    with zero attempts never appears (there's no meaningful pass rate
    to show for it), rather than showing a 0%-with-zero-attempts row
    that would be misleading next to a topic with a real 0% pass rate.
    """

    topics: list[TopicPassRate]


class GetTopicPassRates:
    """Orchestrates Get Topic Pass Rates — start to finish."""

    def __init__(self, *, repository: QuizAttemptRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self) -> GetTopicPassRatesResult:
        """Group every recorded QuizAttempt by topic (across every
        student) into an attempted/passed/failed/pass_rate rollup.
        """
        attempts = self._repository.find_all()

        counts_by_topic: dict[str, list[int]] = {}
        # Insertion order preserved (dict, Python 3.7+) — topics appear
        # in the order they were first attempted, same convention
        # `GetMyProgressByTopic` already follows.
        for attempt in attempts:
            counts = counts_by_topic.setdefault(attempt.topic, [0, 0])
            if attempt.passed:
                counts[0] += 1
            else:
                counts[1] += 1

        topics = [
            TopicPassRate(
                topic=topic,
                attempted=passed_count + failed_count,
                passed=passed_count,
                failed=failed_count,
                pass_rate=(passed_count / (passed_count + failed_count)) * 100,
            )
            for topic, (passed_count, failed_count) in counts_by_topic.items()
        ]

        return GetTopicPassRatesResult(topics=topics)
