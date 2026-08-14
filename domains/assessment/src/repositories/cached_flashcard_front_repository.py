"""CachedFlashcardFront Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.assessment.src.aggregates.cached_flashcard_front import (
    CachedFlashcardFront,
)


@runtime_checkable
class CachedFlashcardFrontRepository(Protocol):
    """Port for persisting and looking up cached flashcard fronts —
    Assessment Batch-05 (ADR-011 point 1). Exact parallel to
    `CachedQuizQuestionRepository` — see that port's own docstring.
    """

    def find_by_source_fact_id(
        self, source_fact_id: str
    ) -> CachedFlashcardFront | None:
        """Return the cached front for a Fact, or None if nothing has
        been cached for it yet.
        """
        ...

    def save(self, cached_front: CachedFlashcardFront) -> None:
        """Persist a newly cached front."""
        ...
