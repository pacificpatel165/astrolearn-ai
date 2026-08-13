"""In-memory fake implementing QuizAttemptRepository, for tests only.

Not a production adapter — same purpose every other domain's own
`InMemory*Repository` fake serves: proves the port's contract is
coherent and usable, and lets apps/analytics's use-case tests run
without a real database.
"""

from __future__ import annotations

from domains.analytics.src.aggregates.quiz_attempt import QuizAttempt
from domains.analytics.src.value_objects.quiz_attempt_id import QuizAttemptId


class InMemoryQuizAttemptRepository:
    """Dictionary-backed stand-in for the QuizAttemptRepository port."""

    def __init__(self) -> None:
        self._attempts: dict[QuizAttemptId, QuizAttempt] = {}

    def save(self, attempt: QuizAttempt) -> None:
        """Persist a new QuizAttempt."""
        self._attempts[attempt.id] = attempt

    def find_by_learner(self, learner_id: str) -> list[QuizAttempt]:
        """Return every QuizAttempt for the given learner, oldest
        `completed_at` first — same ordering convention every other
        repository's own "everything" queries use.
        """
        matches = [
            attempt
            for attempt in self._attempts.values()
            if attempt.learner_id == learner_id
        ]
        return sorted(matches, key=lambda attempt: attempt.completed_at)

    def find_all(self) -> list[QuizAttempt]:
        """Return every QuizAttempt, oldest `completed_at` first."""
        return sorted(self._attempts.values(), key=lambda attempt: attempt.completed_at)
