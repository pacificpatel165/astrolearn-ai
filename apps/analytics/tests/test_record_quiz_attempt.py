"""End-to-end test for RecordQuizAttempt, wired against the in-memory fake."""

from __future__ import annotations

from domains.analytics.tests.repositories.in_memory_quiz_attempt_repository import (
    InMemoryQuizAttemptRepository,
)

from apps.analytics.use_cases import RecordQuizAttempt, RecordQuizAttemptRequest


class TestRecordQuizAttempt:
    def test_persists_and_returns_the_attempt(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        use_case = RecordQuizAttempt(repository=repository)

        result = use_case.execute(
            RecordQuizAttemptRequest(
                learner_id="learner-1",
                quiz_id="quiz-1",
                topic="Mars",
                total_questions=4,
                correct_count=3,
            )
        )

        assert result.attempt.learner_id == "learner-1"
        assert result.attempt.score_percentage == 75
        assert repository.find_all() == [result.attempt]
