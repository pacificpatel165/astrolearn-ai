"""End-to-end test for the ListTopics use case."""

from __future__ import annotations

import pytest

from apps.knowledge.use_cases import ListTopics
from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.value_objects import FactContent, Topic
from domains.knowledge.tests.repositories.in_memory_fact_repository import (
    InMemoryFactRepository,
)


@pytest.fixture
def repository() -> InMemoryFactRepository:
    return InMemoryFactRepository()


@pytest.fixture
def list_topics(repository: InMemoryFactRepository) -> ListTopics:
    return ListTopics(repository=repository)


def _make_fact(content: str, topic: str) -> Fact:
    return Fact.create(
        content=FactContent.from_string(content),
        topic=Topic.from_string(topic),
    )


class TestListTopics:
    def test_returns_every_distinct_topic(self, list_topics, repository) -> None:
        repository.save(_make_fact("Mars has two moons.", "Mars"))
        repository.save(_make_fact("Mars has a thin atmosphere.", "Mars"))
        repository.save(_make_fact("Jupiter is the largest planet.", "Jupiter"))

        result = list_topics.execute()

        assert {topic.value for topic in result.topics} == {"Mars", "Jupiter"}

    def test_returns_empty_list_when_nothing_added(self, list_topics) -> None:
        result = list_topics.execute()

        assert result.topics == []
