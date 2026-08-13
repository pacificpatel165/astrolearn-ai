"""Contract tests for the QuizAttemptRepository port.

Same convention `test_fact_repository_contract.py` established: written
against the port's contract, exercising InMemoryQuizAttemptRepository —
a future real adapter's assertions should hold against these same
tests.
"""

from __future__ import annotations

from datetime import timedelta

from domains.analytics.src.aggregates import QuizAttempt
from domains.analytics.src.repositories import QuizAttemptRepository
from domains.analytics.src.value_objects import QuizAttemptId

from .in_memory_quiz_attempt_repository import InMemoryQuizAttemptRepository


def _make_attempt(
    learner_id: str = "learner-1", quiz_id: str = "quiz-1"
) -> QuizAttempt:
    return QuizAttempt.create(
        learner_id=learner_id,
        quiz_id=quiz_id,
        topic="Mars",
        total_questions=4,
        correct_count=3,
    )


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_quiz_attempt_repository_protocol(
        self,
    ) -> None:
        repository = InMemoryQuizAttemptRepository()

        assert isinstance(repository, QuizAttemptRepository)


class TestSaveAndFindAll:
    def test_save_then_find_all_returns_the_attempt(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        attempt = _make_attempt()

        repository.save(attempt)

        assert repository.find_all() == [attempt]

    def test_find_all_returns_empty_list_when_nothing_saved(self) -> None:
        repository = InMemoryQuizAttemptRepository()

        assert repository.find_all() == []

    def test_find_all_orders_oldest_completed_at_first(self) -> None:
        repository = InMemoryQuizAttemptRepository()

        newer = _make_attempt()
        older = QuizAttempt(
            id=QuizAttemptId.new(),
            learner_id="learner-1",
            quiz_id="quiz-2",
            topic="Saturn",
            total_questions=2,
            correct_count=1,
            completed_at=newer.completed_at - timedelta(days=1),
        )

        repository.save(newer)
        repository.save(older)

        results = repository.find_all()

        assert [attempt.id for attempt in results] == [older.id, newer.id]


class TestFindByLearner:
    def test_returns_only_attempts_matching_the_learner(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        mine = _make_attempt(learner_id="learner-1")
        someone_elses = _make_attempt(learner_id="learner-2")

        repository.save(mine)
        repository.save(someone_elses)

        results = repository.find_by_learner("learner-1")

        assert results == [mine]

    def test_returns_empty_list_when_no_attempt_matches(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        repository.save(_make_attempt(learner_id="learner-1"))

        assert repository.find_by_learner("learner-2") == []
