"""End-to-end test for the ImportFacts use case."""

from __future__ import annotations

import pytest

from apps.knowledge.use_cases import FactImportEntry, ImportFacts, ImportFactsRequest
from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.value_objects import FactContent, Topic
from domains.knowledge.tests.fakes.fake_fact_indexing_queue import (
    FakeFactIndexingQueue,
)
from domains.knowledge.tests.repositories.in_memory_fact_repository import (
    InMemoryFactRepository,
)


@pytest.fixture
def repository() -> InMemoryFactRepository:
    return InMemoryFactRepository()


@pytest.fixture
def indexing_queue() -> FakeFactIndexingQueue:
    return FakeFactIndexingQueue()


@pytest.fixture
def import_facts(
    repository: InMemoryFactRepository, indexing_queue: FakeFactIndexingQueue
) -> ImportFacts:
    return ImportFacts(repository=repository, indexing_queue=indexing_queue)


def _make_fact(content: str, topic: str) -> Fact:
    return Fact.create(
        content=FactContent.from_string(content),
        topic=Topic.from_string(topic),
    )


class TestImportFacts:
    def test_creates_every_valid_entry(self, import_facts, repository) -> None:
        result = import_facts.execute(
            ImportFactsRequest(
                entries=[
                    FactImportEntry(content="Mars has two moons.", topic="Mars"),
                    FactImportEntry(
                        content="Jupiter is the largest planet.", topic="Jupiter"
                    ),
                ]
            )
        )

        assert len(result.created) == 2
        assert result.skipped == []
        assert len(repository.find_all()) == 2

    def test_skips_empty_content_and_reports_why(self, import_facts) -> None:
        result = import_facts.execute(
            ImportFactsRequest(entries=[FactImportEntry(content="", topic="Mars")])
        )

        assert result.created == []
        assert len(result.skipped) == 1
        assert result.skipped[0].reason == "invalid_content"

    def test_skips_empty_topic_and_reports_why(self, import_facts) -> None:
        result = import_facts.execute(
            ImportFactsRequest(
                entries=[FactImportEntry(content="Mars has two moons.", topic="")]
            )
        )

        assert result.created == []
        assert len(result.skipped) == 1
        assert result.skipped[0].reason == "invalid_topic"

    def test_still_imports_valid_entries_alongside_invalid_ones(
        self, import_facts
    ) -> None:
        result = import_facts.execute(
            ImportFactsRequest(
                entries=[
                    FactImportEntry(content="Mars has two moons.", topic="Mars"),
                    FactImportEntry(content="", topic="Mars"),
                ]
            )
        )

        assert len(result.created) == 1
        assert len(result.skipped) == 1

    def test_skips_duplicate_of_an_existing_fact(
        self, import_facts, repository
    ) -> None:
        repository.save(_make_fact("Mars has two moons.", "Mars"))

        result = import_facts.execute(
            ImportFactsRequest(
                entries=[FactImportEntry(content="Mars has two moons.", topic="Mars")]
            )
        )

        assert result.created == []
        assert len(result.skipped) == 1
        assert result.skipped[0].reason == "duplicate"

    def test_duplicate_check_is_case_insensitive_and_trimmed(
        self, import_facts, repository
    ) -> None:
        repository.save(_make_fact("Mars has two moons.", "Mars"))

        result = import_facts.execute(
            ImportFactsRequest(
                entries=[
                    FactImportEntry(content="  mars has two moons. ", topic="Mars")
                ]
            )
        )

        assert result.created == []
        assert result.skipped[0].reason == "duplicate"

    def test_skips_duplicate_within_the_same_file(self, import_facts) -> None:
        result = import_facts.execute(
            ImportFactsRequest(
                entries=[
                    FactImportEntry(content="Mars has two moons.", topic="Mars"),
                    FactImportEntry(content="Mars has two moons.", topic="Mars"),
                ]
            )
        )

        assert len(result.created) == 1
        assert len(result.skipped) == 1
        assert result.skipped[0].reason == "duplicate"

    def test_returns_empty_result_for_an_empty_file(self, import_facts) -> None:
        result = import_facts.execute(ImportFactsRequest(entries=[]))

        assert result.created == []
        assert result.skipped == []

    def test_enqueues_indexing_for_every_created_fact_but_not_skipped_ones(
        self, import_facts, indexing_queue
    ) -> None:
        result = import_facts.execute(
            ImportFactsRequest(
                entries=[
                    FactImportEntry(content="Mars has two moons.", topic="Mars"),
                    FactImportEntry(content="", topic="Mars"),  # skipped
                    FactImportEntry(
                        content="Jupiter is the largest planet.", topic="Jupiter"
                    ),
                ]
            )
        )

        assert len(result.created) == 2
        assert indexing_queue.enqueued == [fact.id for fact in result.created]
