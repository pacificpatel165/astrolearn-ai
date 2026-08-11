"""End-to-end test for the ListFactsByTopic use case."""

from __future__ import annotations

import pytest

from apps.knowledge.use_cases import ListFactsByTopic, ListFactsByTopicRequest
from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.exceptions import InvalidTopicError
from domains.knowledge.src.value_objects import FactContent, Topic
from domains.knowledge.tests.repositories.in_memory_fact_repository import (
    InMemoryFactRepository,
)


@pytest.fixture
def repository() -> InMemoryFactRepository:
    return InMemoryFactRepository()


@pytest.fixture
def list_facts_by_topic(repository: InMemoryFactRepository) -> ListFactsByTopic:
    return ListFactsByTopic(repository=repository)


def _make_fact(content: str, topic: str) -> Fact:
    return Fact.create(
        content=FactContent.from_string(content),
        topic=Topic.from_string(topic),
    )


class TestListFactsByTopic:
    def test_returns_only_facts_matching_the_topic(
        self, list_facts_by_topic, repository
    ) -> None:
        mars_fact = _make_fact("Mars has two moons.", "Mars")
        jupiter_fact = _make_fact("Jupiter is the largest planet.", "Jupiter")
        repository.save(mars_fact)
        repository.save(jupiter_fact)

        result = list_facts_by_topic.execute(ListFactsByTopicRequest(topic="Mars"))

        assert [fact.id for fact in result.facts] == [mars_fact.id]

    def test_returns_empty_list_when_no_fact_matches(self, list_facts_by_topic) -> None:
        result = list_facts_by_topic.execute(ListFactsByTopicRequest(topic="Saturn"))

        assert result.facts == []

    def test_rejects_an_empty_topic(self, list_facts_by_topic) -> None:
        with pytest.raises(InvalidTopicError):
            list_facts_by_topic.execute(ListFactsByTopicRequest(topic=""))
