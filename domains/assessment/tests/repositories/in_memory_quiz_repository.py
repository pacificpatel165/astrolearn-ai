"""In-memory fake implementing QuizRepository, for tests only.

Not a production adapter — same purpose `InMemoryFactRepository` serves:
proves the port's contract is coherent and usable, and lets
apps/assessment's use-case tests run without a real database. A real
SQLAlchemy-backed adapter is deliberately deferred (same "nothing real
to bind yet" call Knowledge's own Batch-01 made) until this design has
settled.
"""

from __future__ import annotations

from domains.assessment.src.aggregates.quiz import Quiz
from domains.assessment.src.value_objects.quiz_id import QuizId


class InMemoryQuizRepository:
    """Dictionary-backed stand-in for the QuizRepository port."""

    def __init__(self) -> None:
        self._quizzes: dict[QuizId, Quiz] = {}

    def save(self, quiz: Quiz) -> None:
        """Persist a new Quiz."""
        self._quizzes[quiz.id] = quiz

    def find_all(self) -> list[Quiz]:
        """Return every saved Quiz — test-only helper, not part of the
        `QuizRepository` port (which declares `save` only, see that
        port's own docstring); useful here for asserting what a use
        case persisted without threading a lookup id through the test.
        """
        return list(self._quizzes.values())
