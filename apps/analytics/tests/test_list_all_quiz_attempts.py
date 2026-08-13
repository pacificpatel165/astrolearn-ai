"""End-to-end test for ListAllQuizAttempts, wired against the in-memory fake."""

from __future__ import annotations

from domains.analytics.src.aggregates import QuizAttempt
from domains.analytics.tests.repositories.in_memory_quiz_attempt_repository import (
    InMemoryQuizAttemptRepository,
)

from apps.analytics.use_cases import ListAllQuizAttempts


def _attempt(learner_id: str) -> QuizAttempt:
    return QuizAttempt.create(
        learner_id=learner_id,
        quiz_id="quiz-1",
        topic="Mars",
        total_questions=4,
        correct_count=3,
    )


class TestListAllQuizAttempts:
    def test_returns_every_learners_attempts(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        first = _attempt("learner-1")
        second = _attempt("learner-2")
        repository.save(first)
        repository.save(second)
        use_case = ListAllQuizAttempts(repository=repository)

        result = use_case.execute()

        assert result.attempts == [first, second]

    def test_returns_empty_list_when_nothing_recorded(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        use_case = ListAllQuizAttempts(repository=repository)

        result = use_case.execute()

        assert result.attempts == []
