"""FlashcardGenerated Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.assessment.src.value_objects import FlashcardId


@dataclass(frozen=True, slots=True)
class FlashcardGenerated:
    """Published when a new Flashcard is generated from a Fact.

    One event per Flashcard, not one per generation batch — a Flashcard
    is its own independent aggregate (Batch-01's confirmed design), so
    each one fires its own event, same as `FactAdded` firing once per
    Fact even when Facts are imported in bulk (`ImportFacts`).
    """

    flashcard_id: FlashcardId
    topic: str
    source_fact_id: str
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
