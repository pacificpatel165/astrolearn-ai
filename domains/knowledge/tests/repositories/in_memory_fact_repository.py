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
from domains.knowledge.src.value_objects.topic import Topic


class InMemoryFactRepository:
    """Dictionary-backed stand-in for the FactRepository port."""

    def __init__(self) -> None:
        self._facts: dict[FactId, Fact] = {}

    def save(self, fact: Fact) -> None:
        """Persist a new Fact."""
        self._facts[fact.id] = fact

    def find_by_id(self, fact_id: FactId) -> Fact | None:
        """Return the Fact with the given id, or None if it doesn't
        exist."""
        return self._facts.get(fact_id)

    def find_all(self) -> list[Fact]:
        """Return every Fact, oldest `created_at` first — same ordering
        convention Identity's repositories use for their own
        "everything" queries.
        """
        return sorted(self._facts.values(), key=lambda fact: fact.created_at)

    def find_by_topic(self, topic: Topic) -> list[Fact]:
        """Return every Fact tagged with the given Topic, oldest first —
        same ordering as `find_all`.
        """
        matches = [fact for fact in self._facts.values() if fact.topic == topic]
        return sorted(matches, key=lambda fact: fact.created_at)

    def find_all_topics(self) -> list[Topic]:
        """Return every distinct Topic in use, alphabetically — a
        browsable list an Admin/learner picks from, so predictable order
        matters more than insertion history (same reasoning
        `SqlAlchemyRoleRepository.find_all`'s alphabetical order gives
        for its own catalog).
        """
        unique_topics = {fact.topic for fact in self._facts.values()}
        return sorted(unique_topics, key=lambda topic: topic.value)
