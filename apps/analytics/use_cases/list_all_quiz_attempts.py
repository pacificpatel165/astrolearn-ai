"""ListAllQuizAttempts Use Case — apps/analytics's Application layer.

Analytics Batch-01's Admin-facing read capability: "Admin have access to
Analytics Domain and see the progress" (Prashant, 2026-08-13). Returns
every learner's attempts — access control (restricting this to Admin
callers) is an HTTP-layer concern, same as every other Admin-only
endpoint in this codebase (e.g. Identity's role management); this use
case itself has no notion of "who is allowed to call it."
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.analytics.src.aggregates import QuizAttempt
from domains.analytics.src.repositories import QuizAttemptRepository


@dataclass(frozen=True, slots=True)
class ListAllQuizAttemptsResult:
    """Output for the List All Quiz Attempts use case."""

    attempts: list[QuizAttempt]


class ListAllQuizAttempts:
    """Orchestrates List All Quiz Attempts — start to finish."""

    def __init__(self, *, repository: QuizAttemptRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self) -> ListAllQuizAttemptsResult:
        """Return every QuizAttempt across every learner."""
        attempts = self._repository.find_all()

        return ListAllQuizAttemptsResult(attempts=attempts)
