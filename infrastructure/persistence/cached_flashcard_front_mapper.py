"""Mapping between the CachedFlashcardFront aggregate and its ORM row
shape. Exact parallel to `cached_quiz_question_mapper.py`.
"""

from __future__ import annotations

from domains.assessment.src.aggregates.cached_flashcard_front import (
    CachedFlashcardFront,
)
from domains.assessment.src.value_objects import CachedFlashcardFrontId

from .models.cached_flashcard_front_model import CachedFlashcardFrontModel


def to_model(cached_front: CachedFlashcardFront) -> CachedFlashcardFrontModel:
    """Build a brand-new ORM row from a CachedFlashcardFront (for inserts)."""
    return CachedFlashcardFrontModel(
        id=cached_front.id.value,
        source_fact_id=cached_front.source_fact_id,
        front=cached_front.front,
        cached_at=cached_front.cached_at,
    )


def to_domain(model: CachedFlashcardFrontModel) -> CachedFlashcardFront:
    """Reconstruct a CachedFlashcardFront from an ORM row."""
    return CachedFlashcardFront(
        id=CachedFlashcardFrontId(model.id),
        source_fact_id=model.source_fact_id,
        front=model.front,
        cached_at=model.cached_at,
    )
