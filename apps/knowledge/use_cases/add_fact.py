"""AddFact Use Case — apps/knowledge's Application layer.

The Knowledge Domain's first use case — same role Identity's
RegisterIdentity played for that domain: the smallest real vertical
slice, proving the domains/apps split and the FactRepository port work
end to end before anything else gets built on top.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.events import DomainEvent
from domains.knowledge.src.repositories import FactRepository
from domains.knowledge.src.value_objects import FactContent, Topic


@dataclass(frozen=True, slots=True)
class AddFactRequest:
    """Input for the Add Fact use case."""

    content: str
    topic: str


@dataclass(frozen=True, slots=True)
class AddFactResult:
    """Output for the Add Fact use case.

    Carries the domain events produced alongside the Fact itself, same
    reasoning `RegisterIdentityResult` gives: nothing downstream exists
    yet to publish them, so whoever calls this use case decides what to
    do with them.
    """

    fact: Fact
    events: list[DomainEvent]


class AddFact:
    """Orchestrates Add Fact — start to finish.

    Contains no business rules itself, same discipline every use case in
    this codebase follows: validation (is the content non-empty, within
    length) is delegated to `FactContent`/`Topic`; this class only calls
    the right pieces in the right order.
    """

    def __init__(self, *, repository: FactRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self, request: AddFactRequest) -> AddFactResult:
        """Add a new Fact to the knowledge base."""

        content = FactContent.from_string(request.content)
        topic = Topic.from_string(request.topic)

        fact = Fact.create(content=content, topic=topic)

        self._repository.save(fact)

        events = fact.pull_domain_events()

        return AddFactResult(fact=fact, events=events)
