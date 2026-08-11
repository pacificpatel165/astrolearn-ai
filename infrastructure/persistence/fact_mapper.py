"""Mapping between the Fact aggregate and its ORM row shape.

Same one-file-knows-both-shapes convention `identity_mapper.py`/
`role_mapper.py` established: `SqlAlchemyFactRepository` only
orchestrates (query, translate exceptions, commit), never maps.

Unlike `role_mapper.py`, `created_at` here is a real business timestamp
— `Fact.created_at` is set once, at `Fact.create()` time, and carried
through unchanged. This module never generates its own timestamp; it
only round-trips the aggregate's own value.
"""

from __future__ import annotations

from domains.knowledge.src.aggregates.fact import Fact
from domains.knowledge.src.value_objects import FactContent, FactId, Topic

from .models.fact_model import FactModel


def to_model(fact: Fact) -> FactModel:
    """Build a brand-new ORM row from a Fact aggregate (for inserts)."""
    return FactModel(
        id=fact.id.value,
        content=fact.content.value,
        topic=fact.topic.value,
        created_at=fact.created_at,
    )


def to_domain(model: FactModel) -> Fact:
    """Reconstruct a Fact aggregate from an ORM row.

    Uses `Fact.__init__` directly, not `Fact.create()` — reconstructing
    a Fact that already exists must never re-fire `FactAdded`, same
    reasoning `Fact.__init__`'s own docstring gives.
    """
    return Fact(
        id=FactId(model.id),
        content=FactContent.from_string(model.content),
        topic=Topic.from_string(model.topic),
        created_at=model.created_at,
    )
