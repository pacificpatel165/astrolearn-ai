"""Fact Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.knowledge.src.aggregates.fact import Fact
from domains.knowledge.src.value_objects.topic import Topic


@runtime_checkable
class FactRepository(Protocol):
    """Port for persisting and retrieving Fact aggregates.

    Same reasoning as Identity's `IdentityRepository`: the domain's
    declared persistence contract, expressed in business language, not
    storage language — satisfied structurally by whatever adapter exists
    (an in-memory fake for tests; `SqlAlchemyFactRepository` for real
    use, Batch-02).

    Four operations, each added only once a real use case needed it —
    `save`/`find_all` from Batch-01; `find_by_topic`/`find_all_topics`
    added here in Batch-04 for topic-aware querying (`GET /facts?topic=`,
    `GET /topics`). `find_by_id`, `delete`, and so on still don't exist —
    same "add it when something asks for it" discipline
    `IdentityRepository`'s own docstring has followed since Batch-05.
    """

    def save(self, fact: Fact) -> None:
        """Persist a new Fact."""
        ...

    def find_all(self) -> list[Fact]:
        """Return every Fact in the knowledge base."""
        ...

    def find_by_topic(self, topic: Topic) -> list[Fact]:
        """Return every Fact tagged with the given Topic."""
        ...

    def find_all_topics(self) -> list[Topic]:
        """Return every distinct Topic currently in use, no duplicates.

        Derived from the Facts that exist — Topic is a flat tag on
        `Fact`, not its own manageable catalog (`Topic`'s own docstring),
        so there's no separate "topics" table to query; this is a
        distinct-values query over `facts.topic`.
        """
        ...
