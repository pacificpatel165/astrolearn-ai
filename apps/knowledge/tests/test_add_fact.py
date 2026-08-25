"""End-to-end test for the AddFact use case."""

from __future__ import annotations

import pytest

from apps.knowledge.use_cases import AddFact, AddFactRequest
from domains.knowledge.src.events import FactAdded
from domains.knowledge.src.exceptions import InvalidFactContentError, InvalidTopicError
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
def add_fact(
    repository: InMemoryFactRepository, indexing_queue: FakeFactIndexingQueue
) -> AddFact:
    return AddFact(repository=repository, indexing_queue=indexing_queue)


class TestAddFact:
    def test_creates_a_fact(self, add_fact) -> None:
        result = add_fact.execute(
            AddFactRequest(content="Mars has two moons.", topic="Mars")
        )

        assert result.fact.content.value == "Mars has two moons."
        assert result.fact.topic.value == "Mars"

    def test_persists_the_fact(self, add_fact, repository) -> None:
        result = add_fact.execute(
            AddFactRequest(content="Mars has two moons.", topic="Mars")
        )

        assert repository.find_all() == [result.fact]

    def test_returns_fact_added_event(self, add_fact) -> None:
        result = add_fact.execute(
            AddFactRequest(content="Mars has two moons.", topic="Mars")
        )

        assert len(result.events) == 1
        assert isinstance(result.events[0], FactAdded)
        assert result.events[0].fact_id == result.fact.id

    def test_raises_on_empty_content(self, add_fact) -> None:
        with pytest.raises(InvalidFactContentError):
            add_fact.execute(AddFactRequest(content="", topic="Mars"))

    def test_raises_on_empty_topic(self, add_fact) -> None:
        with pytest.raises(InvalidTopicError):
            add_fact.execute(AddFactRequest(content="Mars has two moons.", topic=""))

    def test_two_facts_with_the_same_topic_both_persist(
        self, add_fact, repository
    ) -> None:
        add_fact.execute(AddFactRequest(content="Mars has two moons.", topic="Mars"))
        add_fact.execute(
            AddFactRequest(content="Mars is called the Red Planet.", topic="Mars")
        )

        assert len(repository.find_all()) == 2

    def test_enqueues_indexing_for_the_new_fact(self, add_fact, indexing_queue) -> None:
        result = add_fact.execute(
            AddFactRequest(content="Mars has two moons.", topic="Mars")
        )

        assert indexing_queue.enqueued == [result.fact.id]
