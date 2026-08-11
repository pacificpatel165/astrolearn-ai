"""Fact Aggregate."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from domains.knowledge.src.events import DomainEvent, FactAdded
from domains.knowledge.src.value_objects import FactContent, FactId, Topic


class Fact:
    """Represents the Fact aggregate root — the Knowledge Domain's core
    unit: one discrete, self-contained piece of astronomy knowledge,
    grouped under a Topic tag.

    Deliberately small for this first slice: no state machine (nothing
    like Identity's PENDING_VERIFICATION/ACTIVE/... — a Fact simply
    exists once added), no revision history, no author/source
    attribution. Those are all real future needs once there's an actual
    review or editing workflow; nothing asks for them yet, and adding
    them now would be exactly the kind of speculative modeling this
    project's own conventions (see RegisterIdentity's history) warn
    against.
    """

    __slots__: Final = (
        "_id",
        "_content",
        "_topic",
        "_created_at",
        "_domain_events",
    )

    def __init__(
        self,
        *,
        id: FactId,
        content: FactContent,
        topic: Topic,
        created_at: datetime,
    ) -> None:
        """Initialize an existing Fact.

        Plain constructor, not `create()` — see `create()`'s own
        docstring for why the two are kept separate (same reasoning
        Identity's `__init__` vs. `Identity.create()` already
        established: reconstructing a Fact that already exists must
        never re-fire `FactAdded`).
        """
        self._id = id
        self._content = content
        self._topic = topic
        self._created_at = created_at
        self._domain_events: list[DomainEvent] = []

    @classmethod
    def create(cls, *, content: FactContent, topic: Topic) -> "Fact":
        """Create a new Fact and record the FactAdded event."""

        fact = cls(
            id=FactId.new(),
            content=content,
            topic=topic,
            created_at=datetime.now(UTC),
        )

        fact._record_event(FactAdded(fact_id=fact.id, topic=fact.topic))

        return fact

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> FactId:
        """Return the fact's identifier."""
        return self._id

    @property
    def content(self) -> FactContent:
        """Return the fact's content."""
        return self._content

    @property
    def topic(self) -> Topic:
        """Return the topic this fact is grouped under."""
        return self._topic

    @property
    def created_at(self) -> datetime:
        """Return when this fact was added."""
        return self._created_at

    # ------------------------------------------------------------------
    # Domain events
    # ------------------------------------------------------------------

    def _record_event(self, event: DomainEvent) -> None:
        """Record a domain event produced by this aggregate.

        Same accumulate-then-drain pattern as Identity's own aggregate —
        events sit in memory until the application layer retrieves them
        via `pull_domain_events()`; the aggregate never publishes
        anything itself.
        """
        self._domain_events.append(event)

    def pull_domain_events(self) -> list[DomainEvent]:
        """Return and clear all domain events recorded since the last pull."""
        events = self._domain_events
        self._domain_events = []
        return events

    # ------------------------------------------------------------------
    # Equality
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        """Compare Facts by identity, not by value — same convention
        every other aggregate/entity in this codebase (Identity, Role)
        follows: two Facts with identical content are still different
        Facts if they have different ids.
        """
        if not isinstance(other, Fact):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on FactId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"Fact(id={self.id!r}, topic={self.topic!r})"
