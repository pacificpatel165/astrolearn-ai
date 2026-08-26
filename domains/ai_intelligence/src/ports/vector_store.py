"""Vector Store Port."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol, runtime_checkable

# ADR-011 point 4: one Qdrant collection holds both Chunks and Facts,
# distinguished by this tag on each point's payload — not two separate
# collections. Defined here (the port), not in infrastructure/, since
# it's a domain-level distinction (what kinds of things this app
# indexes), not a Qdrant-specific detail.
SourceType = Literal["chunk", "fact"]


@dataclass(frozen=True, slots=True)
class SearchResult:
    """One ranked match returned by `VectorStore.search()`.

    `score` is a raw cosine similarity (`QdrantVectorStoreClient` uses
    `Distance.COSINE`, see `ensure_collection()`'s own docstring) — the
    deferred AskQuestion use case (ADR-013 point 7) is what compares
    this against a configured confidence threshold, not this port
    itself; a vector store returning ranked results is a lower-level
    concern than what any particular caller does with them.
    """

    source_type: SourceType
    source_id: str
    topic: str | None
    score: float


@runtime_checkable
class VectorStore(Protocol):
    """Port for indexing embedded content for later similarity search.

    Named `ports/`, same reasoning `EmbeddingClient`/`ObjectStorage`
    give for their own placement — Qdrant persists no domain state this
    app models directly; Postgres remains the single source of truth
    for Chunk/Fact content (ADR-013 Decision point 6, "deliberately not
    the chunk/fact text itself"). This port is a pure index: put a
    vector in (`upsert`), get ranked matches back later (`search`,
    Batch 07 — the confidence-guard query flow, ADR-013 point 7).

    `QdrantVectorStoreClient` (infrastructure/vector_store/, extended in
    Batch 05) is the real adapter; `FakeVectorStore`
    (domains/ai_intelligence/tests/fakes/) is the test fake.
    """

    def ensure_collection(self) -> None:
        """Create the configured collection if it doesn't already exist.

        Idempotent — safe to call before every indexing operation, same
        "check first, no-op if already done" shape
        `infrastructure/persistence/engine.py`'s `initialize_engine`
        already uses for the same reason (no separate bootstrap step to
        remember, see Batch 05's own design discussion).

        Raises:
            VectorStoreException: If the underlying store is
                unreachable or collection creation fails for any
                reason.
        """
        ...

    def upsert(
        self,
        *,
        source_type: SourceType,
        source_id: str,
        topic: str | None,
        vector: list[float],
    ) -> None:
        """Index one embedded Chunk or Fact.

        `source_id` doubles as the Qdrant point id — one vector per
        Chunk/Fact, so no separate id concept is needed. `topic` is
        `None` for a Chunk (Chunks aren't topic-tagged, Facts are) and
        the Fact's own `Topic` value for a Fact.

        Raises:
            VectorStoreException: If the underlying store is
                unreachable or the write fails for any reason.
        """
        ...

    def search(self, *, vector: list[float], limit: int = 1) -> list[SearchResult]:
        """Return the `limit` closest indexed points to `vector`, ranked
        by descending similarity.

        `limit=1` by default — ADR-013 point 7's confidence guard only
        ever looks at the top hit's score today. Returns a list, not a
        single `SearchResult | None`, so a future re-ranking/multi-match
        batch isn't blocked by a singular-result signature; an empty
        list (nothing indexed yet, or the collection doesn't exist)
        is a valid, non-error result — same "no rows" is not a failure
        convention every `find_*` method in this codebase already
        follows.

        Raises:
            VectorStoreException: If the underlying store is
                unreachable or the search fails for any reason.
        """
        ...

    def delete(self, *, source_ids: list[str]) -> None:
        """Remove the indexed vectors for the given `source_id`s.

        Batch 10b: the Admin document-delete action's cascade cleanup —
        without this, a deleted Document's Chunks would keep matching
        real `/ask` questions via a stale Qdrant vector pointing at
        content that no longer exists in Postgres, exactly the
        Qdrant/Postgres drift ADR-013 Decision point 6 already names as
        a real risk. A no-op for any id that was never indexed, or if
        `source_ids` is empty — same "no rows affected isn't an error"
        stance every `delete`/`find_*` method in this codebase takes.

        Raises:
            VectorStoreException: If the underlying store is
                unreachable or the delete fails for any reason.
        """
        ...
