"""ListFactsByTopic Use Case — apps/knowledge's Application layer.

Knowledge Batch-04: a separate use case from `ListFacts`, not that use
case with an optional filter bolted on — `ListFacts` deliberately takes
no request object at all (Batch-01's own "plain pass-through" design);
giving it an optional parameter would break that shape for every caller
that doesn't need filtering. Two small, single-purpose use cases instead,
same as `ListPendingIdentities` staying separate from
`ListAllIdentities` rather than one query with a status filter.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.repositories import FactRepository
from domains.knowledge.src.value_objects import Topic


@dataclass(frozen=True, slots=True)
class ListFactsByTopicRequest:
    """Input for the List Facts By Topic use case."""

    topic: str


@dataclass(frozen=True, slots=True)
class ListFactsByTopicResult:
    """Output for the List Facts By Topic use case.

    No `events` field — a query, same reasoning `ListFactsResult`
    already gives.
    """

    facts: list[Fact]


class ListFactsByTopic:
    """Orchestrates List Facts By Topic — start to finish.

    Validation (is the topic non-empty, within length) is delegated to
    `Topic`, same discipline every use case in this codebase follows.
    """

    def __init__(self, *, repository: FactRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self, request: ListFactsByTopicRequest) -> ListFactsByTopicResult:
        """Return every Fact tagged with the given topic."""

        topic = Topic.from_string(request.topic)

        facts = self._repository.find_by_topic(topic)

        return ListFactsByTopicResult(facts=facts)
