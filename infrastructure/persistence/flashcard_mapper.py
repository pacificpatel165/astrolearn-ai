"""Mapping between the Flashcard aggregate and its ORM row shape.

Same one-file-knows-both-shapes convention as `quiz_mapper.py`. Simpler
than `quiz_mapper.py` — `Flashcard` is a flat aggregate, no nested
entity to flatten into JSON.
"""

from __future__ import annotations

from domains.assessment.src.aggregates.flashcard import Flashcard
from domains.assessment.src.value_objects import FlashcardId

from .models.flashcard_model import FlashcardModel


def to_model(flashcard: Flashcard) -> FlashcardModel:
    """Build a brand-new ORM row from a Flashcard aggregate (for inserts)."""
    return FlashcardModel(
        id=flashcard.id.value,
        topic=flashcard.topic,
        front=flashcard.front,
        back=flashcard.back,
        source_fact_id=flashcard.source_fact_id,
        created_at=flashcard.created_at,
    )


def to_domain(model: FlashcardModel) -> Flashcard:
    """Reconstruct a Flashcard aggregate from an ORM row.

    Uses `Flashcard.__init__` directly, not `Flashcard.create()` — same
    "reconstructing must never re-fire the creation event" reasoning
    `quiz_mapper.py`'s own `to_domain` follows.
    """
    return Flashcard(
        id=FlashcardId(model.id),
        topic=model.topic,
        front=model.front,
        back=model.back,
        source_fact_id=model.source_fact_id,
        created_at=model.created_at,
    )
