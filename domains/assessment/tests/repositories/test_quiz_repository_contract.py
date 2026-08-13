"""Contract tests for the QuizRepository port.

Same convention `test_fact_repository_contract.py` established: written
against the port's contract, exercising InMemoryQuizRepository — a
future real adapter's assertions should hold against these same tests.
"""

from __future__ import annotations

from domains.assessment.src.aggregates import Quiz
from domains.assessment.src.entities import QuizQuestion
from domains.assessment.src.repositories import QuizRepository

from .in_memory_quiz_repository import InMemoryQuizRepository


def _make_quiz(topic: str = "Mars") -> Quiz:
    question = QuizQuestion.create(
        question="How many moons does Mars have?",
        correct_answer="Mars has two moons: Phobos and Deimos.",
        distractors=["One moon.", "Three moons.", "No moons."],
        source_fact_id="fact-1",
    )
    return Quiz.create(topic=topic, questions=[question])


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_quiz_repository_protocol(self) -> None:
        repository = InMemoryQuizRepository()

        assert isinstance(repository, QuizRepository)


class TestSave:
    def test_save_then_find_all_returns_the_quiz(self) -> None:
        repository = InMemoryQuizRepository()
        quiz = _make_quiz()

        repository.save(quiz)

        assert repository.find_all() == [quiz]

    def test_find_all_returns_empty_list_when_nothing_saved(self) -> None:
        repository = InMemoryQuizRepository()

        assert repository.find_all() == []
