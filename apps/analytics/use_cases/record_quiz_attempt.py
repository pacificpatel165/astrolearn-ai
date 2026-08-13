"""RecordQuizAttempt Use Case — apps/analytics's Application layer.

Analytics Batch-01's write-side capability. Takes an already-completed
quiz attempt's raw numbers (learner_id, quiz_id, topic, total_questions,
correct_count) — this use case does not grade anything itself, the
caller (the `/study` GUI, once wired up) already knows the score from
running the interactive quiz client-side. This mirrors the "immediate
per-question feedback" decision: correctness is determined at the
moment the learner answers, not recomputed here.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.analytics.src.aggregates import QuizAttempt
from domains.analytics.src.repositories import QuizAttemptRepository


@dataclass(frozen=True, slots=True)
class RecordQuizAttemptRequest:
    """Input for the Record Quiz Attempt use case."""

    learner_id: str
    quiz_id: str
    topic: str
    total_questions: int
    correct_count: int


@dataclass(frozen=True, slots=True)
class RecordQuizAttemptResult:
    """Output for the Record Quiz Attempt use case."""

    attempt: QuizAttempt


class RecordQuizAttempt:
    """Orchestrates Record Quiz Attempt — start to finish."""

    def __init__(self, *, repository: QuizAttemptRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self, request: RecordQuizAttemptRequest) -> RecordQuizAttemptResult:
        """Create and persist a QuizAttempt from a completed quiz's results."""
        attempt = QuizAttempt.create(
            learner_id=request.learner_id,
            quiz_id=request.quiz_id,
            topic=request.topic,
            total_questions=request.total_questions,
            correct_count=request.correct_count,
        )

        self._repository.save(attempt)

        return RecordQuizAttemptResult(attempt=attempt)
