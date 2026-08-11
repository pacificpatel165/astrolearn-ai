"""Fact Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.knowledge.src.aggregates.fact import Fact


@runtime_checkable
class FactRepository(Protocol):
    """Port for persisting and retrieving Fact aggregates.

    Same reasoning as Identity's `IdentityRepository`: the domain's
    declared persistence contract, expressed in business language, not
    storage language — satisfied structurally by whatever adapter exists
    (an in-memory fake today; a real one once this first slice's design
    has settled, per Prashant's own call to defer persistence).

    Two operations only, deliberately minimal: `save` and `find_all` are
    exactly what `AddFact`/`ListFacts` need and nothing more.
    `find_by_id`, `find_by_topic`, `delete`, and so on all belong here
    the day a real use case actually needs one — same "add it when
    something asks for it" discipline `IdentityRepository`'s own
    docstring has followed since Batch-05.
    """

    def save(self, fact: Fact) -> None:
        """Persist a new Fact."""
        ...

    def find_all(self) -> list[Fact]:
        """Return every Fact in the knowledge base."""
        ...
