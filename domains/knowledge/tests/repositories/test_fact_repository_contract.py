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
