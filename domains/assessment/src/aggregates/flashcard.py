"""Flashcard Aggregate."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from domains.assessment.src.events import DomainEvent, FlashcardGenerated
from domains.assessment.src.value_objects import FlashcardId


class Flashcard:
    """Represents the Flashcard aggregate root — one independent
    front/back study card generated from a single Fact.

    Batch-01's confirmed design (Prashant, 2026-08-13): many independent
    single-card aggregates, one per Fact, *not* grouped into a
    `FlashcardSet` aggregate the way Quiz groups its questions — see
    `Quiz`'s own docstring for the asymmetric-by-design reasoning. A
    learner reviews flashcards one at a time regardless of which topic
    generated them; nothing today needs "this deck of N cards" as a
    single unit the way a Quiz's overall score needs "this quiz of N
    questions" to be one thing.
    """

    __slots__: Final = (
        "_id",
        "_topic",
        "_front",
        "_back",
        "_source_fact_id",
        "_created_at",
        "_domain_events",
    )

    def __init__(
        self,
        *,
        id: FlashcardId,
        topic: str,
        front: str,
        back: str,
        source_fact_id: str,
        created_at: datetime,
    ) -> None:
        """Initialize an existing Flashcard."""
        self._id = id
        self._topic = topic
        self._front = front
        self._back = back
        self._source_fact_id = source_fact_id
        self._created_at = created_at
        self._domain_events: list[DomainEvent] = []

    @classmethod
    def create(
        cls, *, topic: str, front: str, back: str, source_fact_id: str
    ) -> "Flashcard":
        """Create a new Flashcard and record the FlashcardGenerated event.

        `back` is always the source Fact's own content, carried through
        unchanged from `GenerateFlashcardFrontResult.back` — same
        "no LLM involved in scoring, ever" guarantee `QuizQuestion`
        follows for `correct_answer`.
        """
        flashcard = cls(
            id=FlashcardId.new(),
            topic=topic,
            front=front,
            back=back,
            source_fact_id=source_fact_id,
            created_at=datetime.now(UTC),
        )

        flashcard._record_event(
            FlashcardGenerated(
                flashcard_id=flashcard.id,
                topic=flashcard.topic,
                source_fact_id=flashcard.source_fact_id,
            )
        )

        return flashcard

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> FlashcardId:
        """Return the flashcard's identifier."""
        return self._id

    @property
    def topic(self) -> str:
        """Return the topic this flashcard was generated for."""
        return self._topic

    @property
    def front(self) -> str:
        """Return the flashcard's front (the question)."""
        return self._front

    @property
    def back(self) -> str:
        """Return the flashcard's back — always the source Fact's content."""
        return self._back

    @property
    def source_fact_id(self) -> str:
        """Return the id of the Fact this flashcard was generated from."""
        return self._source_fact_id

    @property
    def created_at(self) -> datetime:
        """Return when this flashcard was generated."""
        return self._created_at

    # ------------------------------------------------------------------
    # Domain events
    # ------------------------------------------------------------------

    def _record_event(self, event: DomainEvent) -> None:
        """Record a domain event produced by this aggregate."""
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
        """Compare Flashcards by identity, not by value."""
        if not isinstance(other, Flashcard):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on FlashcardId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"Flashcard(id={self.id!r}, topic={self.topic!r})"
