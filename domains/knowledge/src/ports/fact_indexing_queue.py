"""Fact Indexing Queue Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.knowledge.src.value_objects.fact_id import FactId


@runtime_checkable
class FactIndexingQueue(Protocol):
    """Port for asking the background processing system (Celery) to
    embed and index a just-created Fact.

    Named `ports/`, same reasoning as `DocumentProcessingQueue` —
    enqueuing a job persists no domain state, it's an outbound call to
    an external system (Redis, via Celery).

    Batch 05 (confirmed via AskUserQuestion): Fact indexing is async,
    not inline in `AddFact`/`ImportFacts` — a new Celery task
    (`astrolearn.index_fact`, mirroring `ProcessDocument`'s shape)
    handles the actual embedding/indexing separately, so a bulk
    `ImportFacts` call doesn't block on embedding every entry in the
    same HTTP request, and Fact creation itself is never affected by an
    indexing failure. `CeleryFactIndexingQueue`
    (infrastructure/background/) is the real adapter.
    """

    def enqueue(self, fact_id: FactId) -> None:
        """Ask the background processing system to embed and index the
        given Fact.

        Raises:
            BackgroundException: If the broker is unreachable or the
                enqueue call fails for any reason.
        """
        ...
