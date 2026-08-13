"""Tests for Quiz.create()."""

from __future__ import annotations

import pytest

from domains.assessment.src.aggregates import Quiz
from domains.assessment.src.entities import QuizQuestion
from domains.assessment.src.events import QuizGenerated
from domains.assessment.src.exceptions import QuizMustHaveAtLeastOneQuestionError


def _make_question(source_fact_id: str = "fact-1") -> QuizQuestion:
    return QuizQuestion.create(
        question="How many moons does Mars have?",
        correct_answer="Mars has two moons: Phobos and Deimos.",
        distractors=["One moon.", "Three moons.", "No moons."],
        source_fact_id=source_fact_id,
    )


def _make_quiz(topic: str = "Mars", question_count: int = 2) -> Quiz:
    questions = [
        _make_question(source_fact_id=f"fact-{i}") for i in range(question_count)
    ]
    return Quiz.create(topic=topic, questions=questions)


class TestQuizCreate:
    def test_assigns_a_new_id(self) -> None:
        first = _make_quiz()
        second = _make_quiz()

        assert first.id != second.id

    def test_stores_topic_and_questions(self) -> None:
        question = _make_question()

        quiz = Quiz.create(topic="Mars", questions=[question])

        assert quiz.topic == "Mars"
        assert quiz.questions == [question]

    def test_sets_created_at(self) -> None:
        quiz = _make_quiz()

        assert quiz.created_at is not None

    def test_records_quiz_generated_event(self) -> None:
        quiz = _make_quiz(question_count=3)

        events = quiz.pull_domain_events()

        assert len(events) == 1
        assert isinstance(events[0], QuizGenerated)
        assert events[0].quiz_id == quiz.id
        assert events[0].topic == quiz.topic
        assert events[0].question_count == 3

    def test_pull_domain_events_drains_the_list(self) -> None:
        quiz = _make_quiz()

        quiz.pull_domain_events()

        assert quiz.pull_domain_events() == []

    def test_raises_when_questions_is_empty(self) -> None:
        with pytest.raises(QuizMustHaveAtLeastOneQuestionError):
            Quiz.create(topic="Mars", questions=[])

    def test_questions_property_returns_a_copy(self) -> None:
        quiz = _make_quiz()

        quiz.questions.append(_make_question())

        assert len(quiz.questions) == 2

    def test_two_quizzes_with_the_same_topic_are_not_equal(self) -> None:
        """Equality is by identity, not value."""
        first = _make_quiz()
        second = _make_quiz()

        assert first != second
