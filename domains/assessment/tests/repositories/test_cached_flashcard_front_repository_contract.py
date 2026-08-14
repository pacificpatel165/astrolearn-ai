"""Contract tests for the CachedFlashcardFrontRepository port."""

from __future__ import annotations

from domains.assessment.src.aggregates import CachedFlashcardFront
from domains.assessment.src.repositories import CachedFlashcardFrontRepository

from .in_memory_cached_flashcard_front_repository import (
    InMemoryCachedFlashcardFrontRepository,
)


def _make_cached_front(source_fact_id: str = "fact-1") -> CachedFlashcardFront:
    return CachedFlashcardFront.create(
        source_fact_id=source_fact_id, front="How many moons does Mars have?"
    )


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_cached_flashcard_front_repository_protocol(
        self,
    ) -> None:
        repository = InMemoryCachedFlashcardFrontRepository()

        assert isinstance(repository, CachedFlashcardFrontRepository)


class TestFindBySourceFactId:
    def test_returns_none_when_nothing_cached_for_that_fact(self) -> None:
        repository = InMemoryCachedFlashcardFrontRepository()

        assert repository.find_by_source_fact_id("fact-1") is None

    def test_save_then_find_by_source_fact_id_returns_the_cached_front(self) -> None:
        repository = InMemoryCachedFlashcardFrontRepository()
        cached = _make_cached_front(source_fact_id="fact-1")

        repository.save(cached)

        assert repository.find_by_source_fact_id("fact-1") == cached

    def test_find_by_source_fact_id_is_scoped_to_the_right_fact(self) -> None:
        repository = InMemoryCachedFlashcardFrontRepository()
        repository.save(_make_cached_front(source_fact_id="fact-1"))

        assert repository.find_by_source_fact_id("fact-2") is None
