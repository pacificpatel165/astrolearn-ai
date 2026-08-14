"""Contract tests for the CachedQuizQuestionRepository port."""

from __future__ import annotations

from domains.assessment.src.aggregates import CachedQuizQuestion
from domains.assessment.src.repositories import CachedQuizQuestionRepository

from .in_memory_cached_quiz_question_repository import (
    InMemoryCachedQuizQuestionRepository,
)


def _make_cached_question(source_fact_id: str = "fact-1") -> CachedQuizQuestion:
    return CachedQuizQuestion.create(
        source_fact_id=source_fact_id,
        question="How many moons does Mars have?",
        distractors=["One.", "Three.", "None."],
    )


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_cached_quiz_question_repository_protocol(
        self,
    ) -> None:
        repository = InMemoryCachedQuizQuestionRepository()

        assert isinstance(repository, CachedQuizQuestionRepository)


class TestFindBySourceFactId:
    def test_returns_none_when_nothing_cached_for_that_fact(self) -> None:
        repository = InMemoryCachedQuizQuestionRepository()

        assert repository.find_by_source_fact_id("fact-1") is None

    def test_save_then_find_by_source_fact_id_returns_the_cached_question(
        self,
    ) -> None:
        repository = InMemoryCachedQuizQuestionRepository()
        cached = _make_cached_question(source_fact_id="fact-1")

        repository.save(cached)

        assert repository.find_by_source_fact_id("fact-1") == cached

    def test_find_by_source_fact_id_is_scoped_to_the_right_fact(self) -> None:
        repository = InMemoryCachedQuizQuestionRepository()
        repository.save(_make_cached_question(source_fact_id="fact-1"))

        assert repository.find_by_source_fact_id("fact-2") is None
