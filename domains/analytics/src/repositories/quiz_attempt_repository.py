"""QuizAttempt Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.analytics.src.aggregates.quiz_attempt import QuizAttempt


@runtime_checkable
class QuizAttemptRepository(Protocol):
    """Port for persisting and retrieving QuizAttempt aggregates.

    Three operations from day one, not just `save` — unlike Assessment's
    `QuizRepository`/`FlashcardRepository` (Batch-01, `save` only, since
    nothing read one back yet), this domain's whole point from its first
    batch is reporting: a learner viewing their own history
    (`find_by_learner`) and an Admin viewing everyone's
    (`find_all`) are both real, immediate use cases, not speculative
    future ones.
    """

    def save(self, attempt: QuizAttempt) -> None:
        """Persist a new QuizAttempt."""
        ...

    def find_by_learner(self, learner_id: str) -> list[QuizAttempt]:
        """Return every QuizAttempt recorded for the given learner."""
        ...

    def find_all(self) -> list[QuizAttempt]:
        """Return every QuizAttempt recorded, for any learner."""
        ...
