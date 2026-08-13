"""Tests for QuizQuestion.create()."""

from __future__ import annotations

from domains.assessment.src.entities import QuizQuestion


def _make_question(
    question: str = "How many moons does Mars have?",
    correct_answer: str = "Mars has two moons: Phobos and Deimos.",
    distractors: list[str] | None = None,
    source_fact_id: str = "fact-1",
) -> QuizQuestion:
    return QuizQuestion.create(
        question=question,
        correct_answer=correct_answer,
        distractors=distractors or ["One moon.", "Three moons.", "No moons."],
        source_fact_id=source_fact_id,
    )


class TestQuizQuestionCreate:
    def test_assigns_a_new_id(self) -> None:
        first = _make_question()
        second = _make_question()

        assert first.id != second.id

    def test_stores_question_answer_and_distractors(self) -> None:
        question = _make_question()

        assert question.question == "How many moons does Mars have?"
        assert question.correct_answer == "Mars has two moons: Phobos and Deimos."
        assert question.distractors == ["One moon.", "Three moons.", "No moons."]

    def test_stores_source_fact_id(self) -> None:
        question = _make_question(source_fact_id="fact-42")

        assert question.source_fact_id == "fact-42"

    def test_distractors_property_returns_a_copy(self) -> None:
        """Mutating the returned list must not affect the entity's own
        state — same defensive-copy convention `Quiz.questions` and
        `Fact`'s own value-holding properties follow."""
        question = _make_question()

        question.distractors.append("Mutated.")

        assert question.distractors == ["One moon.", "Three moons.", "No moons."]

    def test_two_questions_with_the_same_content_are_not_equal(self) -> None:
        """Equality is by identity, not value."""
        first = _make_question()
        second = _make_question()

        assert first != second
