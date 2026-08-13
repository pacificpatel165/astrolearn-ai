"""Contract tests for the FlashcardRepository port.

Same convention as `test_quiz_repository_contract.py`.
"""

from __future__ import annotations

from domains.assessment.src.aggregates import Flashcard
from domains.assessment.src.repositories import FlashcardRepository

from .in_memory_flashcard_repository import InMemoryFlashcardRepository


def _make_flashcard(topic: str = "Mars") -> Flashcard:
    return Flashcard.create(
        topic=topic,
        front="How many moons does Mars have?",
        back="Mars has two moons: Phobos and Deimos.",
        source_fact_id="fact-1",
    )


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_flashcard_repository_protocol(
        self,
    ) -> None:
        repository = InMemoryFlashcardRepository()

        assert isinstance(repository, FlashcardRepository)


class TestSave:
    def test_save_then_find_all_returns_the_flashcard(self) -> None:
        repository = InMemoryFlashcardRepository()
        flashcard = _make_flashcard()

        repository.save(flashcard)

        assert repository.find_all() == [flashcard]

    def test_find_all_returns_empty_list_when_nothing_saved(self) -> None:
        repository = InMemoryFlashcardRepository()

        assert repository.find_all() == []
