"""ListTopics Use Case — apps/knowledge's Application layer."""

from __future__ import annotations

from dataclasses import dataclass

from domains.knowledge.src.repositories import FactRepository
from domains.knowledge.src.value_objects import Topic


@dataclass(frozen=True, slots=True)
class ListTopicsResult:
    """Output for the List Topics use case.

    No `events` field — a query, same reasoning `ListFactsResult`
    already gives.
    """

    topics: list[Topic]


class ListTopics:
    """Orchestrates List Topics — start to finish.

    No request object, no domain service, no `save()` — same minimal
    shape as `ListFacts`/`ListAllIdentities`/`ListRoles`.
    """

    def __init__(self, *, repository: FactRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self) -> ListTopicsResult:
        """Return every distinct Topic currently in use."""

        topics = self._repository.find_all_topics()

        return ListTopicsResult(topics=topics)
