"""Contract tests for the FactRepository port.

Same convention `test_identity_repository_contract.py` established:
written against the port's contract, exercising InMemoryFactRepository —
a future real adapter's assertions should hold against these same tests.
"""

from __future__ import annotations

from datetime import timedelta

from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.repositories import FactRepository
from domains.knowledge.src.value_objects import FactContent, FactId, Topic

from .in_memory_fact_repository import InMemoryFactRepository


def _make_fact(content: str = "Mars has two moons.", topic: str = "Mars") -> Fact:
    return Fact.create(
        content=FactContent.from_string(content),
        topic=Topic.from_string(topic),
    )


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_fact_repository_protocol(self) -> None:
        repository = InMemoryFactRepository()

        assert isinstance(repository, FactRepository)


class TestSaveAndFindAll:
    def test_save_then_find_all_returns_the_fact(self) -> None:
        repository = InMemoryFactRepository()
        fact = _make_fact()

        repository.save(fact)

        assert repository.find_all() == [fact]

    def test_find_all_returns_empty_list_when_nothing_saved(self) -> None:
        repository = InMemoryFactRepository()

        assert repository.find_all() == []

    def test_find_all_orders_oldest_created_at_first(self) -> None:
        repository = InMemoryFactRepository()

        newer = _make_fact("Jupiter is the largest planet.", "Jupiter")
        older = Fact(
            id=FactId.new(),
            content=FactContent.from_string("Saturn has rings."),
            topic=Topic.from_string("Saturn"),
            created_at=newer.created_at - timedelta(days=1),
        )

        repository.save(newer)
        repository.save(older)

        results = repository.find_all()

        assert [fact.id for fact in results] == [older.id, newer.id]


class TestFindById:
    def test_returns_the_matching_fact(self) -> None:
        repository = InMemoryFactRepository()
        fact = _make_fact()
        repository.save(fact)

        assert repository.find_by_id(fact.id) == fact

    def test_returns_none_when_not_found(self) -> None:
        repository = InMemoryFactRepository()

        assert repository.find_by_id(FactId.new()) is None


class TestFindByTopic:
    def test_returns_only_facts_matching_the_topic(self) -> None:
        repository = InMemoryFactRepository()
        mars_fact = _make_fact("Mars has two moons.", "Mars")
        jupiter_fact = _make_fact("Jupiter is the largest planet.", "Jupiter")

        repository.save(mars_fact)
        repository.save(jupiter_fact)

        results = repository.find_by_topic(Topic.from_string("Mars"))

        assert results == [mars_fact]

    def test_returns_empty_list_when_no_fact_matches(self) -> None:
        repository = InMemoryFactRepository()
        repository.save(_make_fact())

        results = repository.find_by_topic(Topic.from_string("Saturn"))

        assert results == []

    def test_orders_matches_oldest_created_at_first(self) -> None:
        repository = InMemoryFactRepository()
        newer = _make_fact("Mars has a thin atmosphere.", "Mars")
        older = Fact(
            id=FactId.new(),
            content=FactContent.from_string("Mars has two moons."),
            topic=Topic.from_string("Mars"),
            created_at=newer.created_at - timedelta(days=1),
        )

        repository.save(newer)
        repository.save(older)

        results = repository.find_by_topic(Topic.from_string("Mars"))

        assert [fact.id for fact in results] == [older.id, newer.id]


class TestFindAllTopics:
    def test_returns_every_distinct_topic_alphabetically(self) -> None:
        repository = InMemoryFactRepository()
        repository.save(_make_fact("Jupiter is the largest planet.", "Jupiter"))
        repository.save(_make_fact("Mars has two moons.", "Mars"))
        repository.save(_make_fact("Mars has a thin atmosphere.", "Mars"))

        topics = repository.find_all_topics()

        assert [topic.value for topic in topics] == ["Jupiter", "Mars"]

    def test_returns_empty_list_when_nothing_saved(self) -> None:
        repository = InMemoryFactRepository()

        assert repository.find_all_topics() == []
