"""ListFacts Use Case — apps/knowledge's Application layer."""

from __future__ import annotations

from dataclasses import dataclass

from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.repositories import FactRepository


@dataclass(frozen=True, slots=True)
class ListFactsResult:
    """Output for the List Facts use case.

    No `events` field — a query, nothing happened, nothing worth
    recording, same reasoning every list use case in this codebase
    (ListPendingIdentities, ListAllIdentities, ListRoles) already gives.
    """

    facts: list[Fact]


class ListFacts:
    """Orchestrates List Facts — start to finish.

    No request object, no domain service, no `save()` — a plain
    pass-through to the repository, same minimal shape as
    `ListAllIdentities`/`ListRoles`.
    """

    def __init__(self, *, repository: FactRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self) -> ListFactsResult:
        """Return every Fact in the knowledge base."""

        facts = self._repository.find_all()

        return ListFactsResult(facts=facts)
