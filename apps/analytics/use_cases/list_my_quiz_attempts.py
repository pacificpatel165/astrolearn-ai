"""ListMyQuizAttempts Use Case — apps/analytics's Application layer.

Analytics Batch-01's learner-facing read capability: "his progress
report should be displayed to him" (Prashant, 2026-08-13). Scoped to a
single learner_id, supplied by the caller (the HTTP layer, once it
exists, will pass the calling identity's own id — a learner can only
ever see their own history through this use case, never anyone else's).
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.analytics.src.aggregates import QuizAttempt
from domains.analytics.src.repositories import QuizAttemptRepository


@dataclass(frozen=True, slots=True)
class ListMyQuizAttemptsRequest:
    """Input for the List My Quiz Attempts use case."""

    learner_id: str


@dataclass(frozen=True, slots=True)
class ListMyQuizAttemptsResult:
    """Output for the List My Quiz Attempts use case."""

    attempts: list[QuizAttempt]


class ListMyQuizAttempts:
    """Orchestrates List My Quiz Attempts — start to finish."""

    def __init__(self, *, repository: QuizAttemptRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self, request: ListMyQuizAttemptsRequest) -> ListMyQuizAttemptsResult:
        """Return every QuizAttempt belonging to the given learner."""
        attempts = self._repository.find_by_learner(request.learner_id)

        return ListMyQuizAttemptsResult(attempts=attempts)
