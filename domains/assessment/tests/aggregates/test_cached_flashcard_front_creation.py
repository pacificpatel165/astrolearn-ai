"""Tests for CachedFlashcardFront.create()."""

from __future__ import annotations

from domains.assessment.src.aggregates import CachedFlashcardFront


def _make_cached_front(
    source_fact_id: str = "fact-1",
    front: str = "How many moons does Mars have?",
) -> CachedFlashcardFront:
    return CachedFlashcardFront.create(source_fact_id=source_fact_id, front=front)


class TestCachedFlashcardFrontCreate:
    def test_assigns_a_new_id(self) -> None:
        first = _make_cached_front()
        second = _make_cached_front()

        assert first.id != second.id

    def test_stores_source_fact_id_and_front(self) -> None:
        cached = _make_cached_front(
            source_fact_id="fact-42",
            front="How many moons does Mars have?",
        )

        assert cached.source_fact_id == "fact-42"
        assert cached.front == "How many moons does Mars have?"

    def test_sets_cached_at(self) -> None:
        cached = _make_cached_front()

        assert cached.cached_at is not None

    def test_two_entries_with_the_same_content_are_not_equal(self) -> None:
        """Equality is by identity, not value."""
        first = _make_cached_front()
        second = _make_cached_front()

        assert first != second
