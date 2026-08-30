"""End-to-end test for GetTopicPassRates, wired against the in-memory
fake — no second domain involved, unlike GetAllStudentsProgress/
ListAllQuizAttempts, since this use case never resolves a learner
identity (see the use case's own docstring for why).
"""

from __future__ import annotations

from apps.analytics.use_cases import GetTopicPassRates
from domains.analytics.src.aggregates import QuizAttempt
from domains.analytics.tests.repositories.in_memory_quiz_attempt_repository import (
    InMemoryQuizAttemptRepository,
)


def _attempt(
    learner_id: str,
    topic: str = "Mars",
    total_questions: int = 4,
    correct_count: int = 3,
) -> QuizAttempt:
    return QuizAttempt.create(
        learner_id=learner_id,
        quiz_id="quiz-1",
        topic=topic,
        total_questions=total_questions,
        correct_count=correct_count,
    )


class TestGetTopicPassRates:
    def test_computes_pass_rate_across_every_student_for_one_topic(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        # 4/4 = 100% -> passed
        repository.save(
            _attempt("learner-1", topic="Mars", total_questions=4, correct_count=4)
        )
        # 1/4 = 25% -> failed
        repository.save(
            _attempt("learner-2", topic="Mars", total_questions=4, correct_count=1)
        )
        use_case = GetTopicPassRates(repository=repository)

        result = use_case.execute()

        assert len(result.topics) == 1
        row = result.topics[0]
        assert row.topic == "Mars"
        assert row.attempted == 2
        assert row.passed == 1
        assert row.failed == 1
        assert row.pass_rate == 50.0

    def test_one_row_per_topic(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        repository.save(_attempt("learner-1", topic="Mars"))
        repository.save(_attempt("learner-2", topic="Jupiter"))
        use_case = GetTopicPassRates(repository=repository)

        result = use_case.execute()

        assert {row.topic for row in result.topics} == {"Mars", "Jupiter"}

    def test_100_percent_pass_rate_when_every_attempt_passed(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        repository.save(
            _attempt("learner-1", topic="Mars", total_questions=4, correct_count=4)
        )
        use_case = GetTopicPassRates(repository=repository)

        result = use_case.execute()

        assert result.topics[0].pass_rate == 100.0

    def test_0_percent_pass_rate_when_every_attempt_failed(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        repository.save(
            _attempt("learner-1", topic="Mars", total_questions=4, correct_count=0)
        )
        use_case = GetTopicPassRates(repository=repository)

        result = use_case.execute()

        assert result.topics[0].pass_rate == 0.0

    def test_returns_empty_list_when_nothing_recorded(self) -> None:
        use_case = GetTopicPassRates(repository=InMemoryQuizAttemptRepository())

        result = use_case.execute()

        assert result.topics == []
