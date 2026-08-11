"""In-memory fake implementing FactRepository, for tests only.

Not a production adapter — same purpose `InMemoryIdentityRepository`
serves: proves the port's contract is coherent and usable, and lets
apps/knowledge's use-case tests run without a real database. A real
SQLAlchemy-backed adapter is deliberately deferred (Prashant's own call
for this first slice) until this design has settled.
"""

from __future__ import annotations

from domains.knowledge.src.aggregates.fact import Fact
from domains.knowledge.src.value_objects.fact_id import FactId


class InMemoryFactRepository:
    """Dictionary-backed stand-in for the FactRepository port."""

    def __init__(self) -> None:
        self._facts: dict[FactId, Fact] = {}

    def save(self, fact: Fact) -> None:
        """Persist a new Fact."""
        self._facts[fact.id] = fact

    def find_all(self) -> list[Fact]:
        """Return every Fact, oldest `created_at` first — same ordering
        convention Identity's repositories use for their own
        "everything" queries.
        """
        return sorted(self._facts.values(), key=lambda fact: fact.created_at)
