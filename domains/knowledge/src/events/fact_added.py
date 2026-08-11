"""FactAdded Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.knowledge.src.value_objects.fact_id import FactId
from domains.knowledge.src.value_objects.topic import Topic


@dataclass(frozen=True, slots=True)
class FactAdded:
    """Published when a new Fact is added to the knowledge base."""

    fact_id: FactId
    topic: Topic
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
