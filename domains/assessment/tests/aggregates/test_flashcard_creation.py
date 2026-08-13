"""Tests for Flashcard.create()."""

from __future__ import annotations

from domains.assessment.src.aggregates import Flashcard
from domains.assessment.src.events import FlashcardGenerated


def _make_flashcard(
    topic: str = "Mars",
    front: str = "How many moons does Mars have?",
    back: str = "Mars has two moons: Phobos and Deimos.",
    source_fact_id: str = "fact-1",
) -> Flashcard:
    return Flashcard.create(
        topic=topic, front=front, back=back, source_fact_id=source_fact_id
    )


class TestFlashcardCreate:
    def test_assigns_a_new_id(self) -> None:
        first = _make_flashcard()
        second = _make_flashcard()

        assert first.id != second.id

    def test_stores_topic_front_back_and_source_fact_id(self) -> None:
        flashcard = _make_flashcard(source_fact_id="fact-42")

        assert flashcard.topic == "Mars"
        assert flashcard.front == "How many moons does Mars have?"
        assert flashcard.back == "Mars has two moons: Phobos and Deimos."
        assert flashcard.source_fact_id == "fact-42"

    def test_sets_created_at(self) -> None:
        flashcard = _make_flashcard()

        assert flashcard.created_at is not None

    def test_records_flashcard_generated_event(self) -> None:
        flashcard = _make_flashcard()

        events = flashcard.pull_domain_events()

        assert len(events) == 1
        assert isinstance(events[0], FlashcardGenerated)
        assert events[0].flashcard_id == flashcard.id
        assert events[0].topic == flashcard.topic
        assert events[0].source_fact_id == flashcard.source_fact_id

    def test_pull_domain_events_drains_the_list(self) -> None:
        flashcard = _make_flashcard()

        flashcard.pull_domain_events()

        assert flashcard.pull_domain_events() == []

    def test_two_flashcards_with_the_same_content_are_not_equal(self) -> None:
        """Equality is by identity, not value."""
        first = _make_flashcard()
        second = _make_flashcard()

        assert first != second
