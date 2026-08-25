"""IndexFact Use Case — apps/ai_intelligence's Application layer.

Batch 05 (ADR-013 Decision points 5-6, ADR-011 point 4): embeds a
Fact's content and indexes it into the shared Qdrant collection,
tagged `source_type="fact"`. Runs async, off a Celery task
(`astrolearn.index_fact`) enqueued by `AddFact`/`ImportFacts` — Fact
creation itself is never blocked on or affected by indexing (confirmed
via AskUserQuestion).

Reaches into Knowledge's own `FactRepository` directly, not through a
Knowledge use case — same cross-domain read `apps/assessment/
composition.py` already does via `build_list_facts_by_topic`; nothing
about looking a Fact up is itself an AI Intelligence responsibility,
but embedding/indexing it is (ADR-010), and this use case needs the
real Fact to do that.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.ai_intelligence.src.ports import EmbeddingClient, VectorStore
from domains.knowledge.src.exceptions import FactNotFoundError
from domains.knowledge.src.repositories import FactRepository
from domains.knowledge.src.value_objects import FactId


@dataclass(frozen=True, slots=True)
class IndexFactRequest:
    """Input for the Index Fact use case."""

    fact_id: FactId


@dataclass(frozen=True, slots=True)
class IndexFactResult:
    """Output for the Index Fact use case.

    Deliberately minimal — nothing downstream consumes anything richer
    than "it happened," same reasoning `ProcessDocumentResult` gives
    for carrying exactly what's needed and no more.
    """

    fact_id: FactId


class IndexFact:
    """Orchestrates Index Fact — start to finish.

    No status machine to update the way `ProcessDocument` updates
    `Document.status` — `Fact` has no PENDING/READY/FAILED states
    (Batch 05 confirmed this stays that way; an indexing failure here
    is visible only via the Celery task's own failure log, per
    `index_fact_task.py`'s own docstring), so this use case either
    succeeds outright or raises — there is no partial/terminal state to
    persist.
    """

    def __init__(
        self,
        *,
        fact_repository: FactRepository,
        embedding_client: EmbeddingClient,
        vector_store: VectorStore,
    ) -> None:
        """Initialize with the ports this use case depends on."""
        self._fact_repository = fact_repository
        self._embedding_client = embedding_client
        self._vector_store = vector_store

    def execute(self, request: IndexFactRequest) -> IndexFactResult:
        """Embed and index one Fact."""

        fact = self._fact_repository.find_by_id(request.fact_id)

        if fact is None:
            raise FactNotFoundError(f"No Fact found for id '{request.fact_id}'.")

        vector = self._embedding_client.embed(str(fact.content))

        self._vector_store.ensure_collection()
        self._vector_store.upsert(
            source_type="fact",
            source_id=str(fact.id),
            topic=str(fact.topic),
            vector=vector,
        )

        return IndexFactResult(fact_id=fact.id)
