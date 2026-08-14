"""CachedFlashcardFront Aggregate."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from domains.assessment.src.value_objects import CachedFlashcardFrontId


class CachedFlashcardFront:
    """Represents one LLM-phrased flashcard front, memoized against the
    Fact it was generated from — Assessment Batch-05 (ADR-011 point 1).

    Exact parallel to `CachedQuizQuestion`, kept as two separate small
    aggregates rather than one shared "cached generation" concept —
    Quiz and Flashcard already have asymmetric shapes in this domain
    (see `Quiz`'s own docstring), and the cached payloads are shaped
    differently too (a question plus 3 distractors, vs. just a front
    string — `back` is never cached here, since it is always the
    source Fact's own content and never needs regenerating).

    Only `front` is stored: `GenerateFlashcards` reconstructs `back`
    itself from the Fact it already has in hand. One row per Fact
    (`source_fact_id` unique). Written only after a successful real LLM
    generation, never for a no-LLM template fallback — same "don't let
    a quota outage pollute the cache with a placeholder" reasoning
    `CachedQuizQuestion`'s own docstring gives.

    No domain event on creation — same reasoning as
    `CachedQuizQuestion`.
    """

    __slots__: Final = (
        "_id",
        "_source_fact_id",
        "_front",
        "_cached_at",
    )

    def __init__(
        self,
        *,
        id: CachedFlashcardFrontId,
        source_fact_id: str,
        front: str,
        cached_at: datetime,
    ) -> None:
        """Initialize an existing CachedFlashcardFront."""
        self._id = id
        self._source_fact_id = source_fact_id
        self._front = front
        self._cached_at = cached_at

    @classmethod
    def create(cls, *, source_fact_id: str, front: str) -> "CachedFlashcardFront":
        """Create a new CachedFlashcardFront for a just-generated front."""
        return cls(
            id=CachedFlashcardFrontId.new(),
            source_fact_id=source_fact_id,
            front=front,
            cached_at=datetime.now(UTC),
        )

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> CachedFlashcardFrontId:
        """Return the cache entry's identifier."""
        return self._id

    @property
    def source_fact_id(self) -> str:
        """Return the id of the Fact this front was generated from."""
        return self._source_fact_id

    @property
    def front(self) -> str:
        """Return the cached front text."""
        return self._front

    @property
    def cached_at(self) -> datetime:
        """Return when this front was cached."""
        return self._cached_at

    # ------------------------------------------------------------------
    # Equality
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        """Compare CachedFlashcardFronts by identity, not by value."""
        if not isinstance(other, CachedFlashcardFront):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on CachedFlashcardFrontId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"CachedFlashcardFront(id={self.id!r}, "
            f"source_fact_id={self.source_fact_id!r})"
        )
