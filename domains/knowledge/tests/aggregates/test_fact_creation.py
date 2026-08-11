"""Tests for Fact.create()."""

from __future__ import annotations

from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.events import FactAdded
from domains.knowledge.src.value_objects import FactContent, Topic


def _make_fact(content: str = "Mars has two moons.", topic: str = "Mars") -> Fact:
    return Fact.create(
        content=FactContent.from_string(content),
        topic=Topic.from_string(topic),
    )


class TestFactCreate:
    def test_assigns_a_new_id(self) -> None:
        first = _make_fact()
        second = _make_fact()

        assert first.id != second.id

    def test_stores_content_and_topic(self) -> None:
        fact = _make_fact("Jupiter is the largest planet.", "Jupiter")

        assert fact.content.value == "Jupiter is the largest planet."
        assert fact.topic.value == "Jupiter"

    def test_sets_created_at(self) -> None:
        fact = _make_fact()

        assert fact.created_at is not None

    def test_records_fact_added_event(self) -> None:
        fact = _make_fact()

        events = fact.pull_domain_events()

        assert len(events) == 1
        assert isinstance(events[0], FactAdded)
        assert events[0].fact_id == fact.id
        assert events[0].topic == fact.topic

    def test_pull_domain_events_drains_the_list(self) -> None:
        fact = _make_fact()

        fact.pull_domain_events()

        assert fact.pull_domain_events() == []

    def test_two_facts_with_the_same_content_are_not_equal(self) -> None:
        """Equality is by identity, not value — see Fact.__eq__'s own
        docstring."""
        first = _make_fact()
        second = _make_fact()

        assert first != second
