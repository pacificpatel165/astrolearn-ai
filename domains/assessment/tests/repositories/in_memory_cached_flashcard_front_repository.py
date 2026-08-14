"""In-memory fake implementing CachedFlashcardFrontRepository, for
tests only.
"""

from __future__ import annotations

from domains.assessment.src.aggregates.cached_flashcard_front import (
    CachedFlashcardFront,
)


class InMemoryCachedFlashcardFrontRepository:
    """Dictionary-backed stand-in for the CachedFlashcardFrontRepository
    port, keyed by `source_fact_id` — see
    `InMemoryCachedQuizQuestionRepository`'s own docstring.
    """

    def __init__(self) -> None:
        self._cached_fronts: dict[str, CachedFlashcardFront] = {}

    def find_by_source_fact_id(
        self, source_fact_id: str
    ) -> CachedFlashcardFront | None:
        """Return the cached front for a Fact, or None."""
        return self._cached_fronts.get(source_fact_id)

    def save(self, cached_front: CachedFlashcardFront) -> None:
        """Persist a newly cached front."""
        self._cached_fronts[cached_front.source_fact_id] = cached_front
