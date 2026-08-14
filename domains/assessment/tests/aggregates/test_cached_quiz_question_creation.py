"""Tests for CachedQuizQuestion.create()."""

from __future__ import annotations

from domains.assessment.src.aggregates import CachedQuizQuestion


def _make_cached_question(
    source_fact_id: str = "fact-1",
    question: str = "How many moons does Mars have?",
    distractors: list[str] | None = None,
) -> CachedQuizQuestion:
    return CachedQuizQuestion.create(
        source_fact_id=source_fact_id,
        question=question,
        distractors=distractors or ["One moon.", "Three moons.", "No moons."],
    )


class TestCachedQuizQuestionCreate:
    def test_assigns_a_new_id(self) -> None:
        first = _make_cached_question()
        second = _make_cached_question()

        assert first.id != second.id

    def test_stores_source_fact_id_question_and_distractors(self) -> None:
        cached = _make_cached_question(
            source_fact_id="fact-42",
            question="How many moons does Mars have?",
            distractors=["One.", "Three.", "None."],
        )

        assert cached.source_fact_id == "fact-42"
        assert cached.question == "How many moons does Mars have?"
        assert cached.distractors == ["One.", "Three.", "None."]

    def test_sets_cached_at(self) -> None:
        cached = _make_cached_question()

        assert cached.cached_at is not None

    def test_two_entries_with_the_same_content_are_not_equal(self) -> None:
        """Equality is by identity, not value."""
        first = _make_cached_question()
        second = _make_cached_question()

        assert first != second
