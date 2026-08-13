"""End-to-end test for ListMyQuizAttempts, wired against the in-memory fake."""

from __future__ import annotations

from domains.analytics.src.aggregates import QuizAttempt
from domains.analytics.tests.repositories.in_memory_quiz_attempt_repository import (
    InMemoryQuizAttemptRepository,
)

from apps.analytics.use_cases import ListMyQuizAttempts, ListMyQuizAttemptsRequest


def _attempt(learner_id: str) -> QuizAttempt:
    return QuizAttempt.create(
        learner_id=learner_id,
        quiz_id="quiz-1",
        topic="Mars",
        total_questions=4,
        correct_count=3,
    )


class TestListMyQuizAttempts:
    def test_returns_only_the_requesting_learners_attempts(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        mine = _attempt("learner-1")
        someone_elses = _attempt("learner-2")
        repository.save(mine)
        repository.save(someone_elses)
        use_case = ListMyQuizAttempts(repository=repository)

        result = use_case.execute(ListMyQuizAttemptsRequest(learner_id="learner-1"))

        assert result.attempts == [mine]

    def test_returns_empty_list_when_the_learner_has_no_attempts(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        use_case = ListMyQuizAttempts(repository=repository)

        result = use_case.execute(ListMyQuizAttemptsRequest(learner_id="learner-1"))

        assert result.attempts == []
