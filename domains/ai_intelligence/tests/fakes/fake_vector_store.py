"""In-memory fake implementing VectorStore, for tests only.

Not a production adapter — same purpose every other fake in this
codebase serves: proves the port's contract is usable, and lets
use-case tests run without a real Qdrant instance.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.ai_intelligence.src.ports.vector_store import SearchResult, SourceType


@dataclass(frozen=True, slots=True)
class UpsertedPoint:
    """One recorded `upsert()` call, for tests to assert against."""

    source_type: SourceType
    source_id: str
    topic: str | None
    vector: list[float]


class FakeVectorStore:
    """Stand-in for the VectorStore port.

    `ensure_collection()` is a no-op that just records it was called
    (`ensure_collection_called`) — nothing to actually create in a
    fake. `upsert()` records every call in order (`upserted`), so a
    test can assert on exactly what was indexed, same "record what was
    actually sent" pattern `FakeLLMClient`/`FakeEmbeddingClient` follow.
    `raises` switches `upsert()`/`search()`/`delete()` to raise instead,
    for failure-handling tests. `search_results` is the canned list
    `search()` returns (default `[]`, "nothing matched") — same
    queue-of-canned-responses shape `FakeLLMClient` uses, just a fixed
    list rather than one-per-call, since AskQuestion (the deferred use
    case) only ever calls `search()` once per request. `delete()`
    (Batch 10b) records every `source_id` it was asked to remove
    (`deleted_source_ids`), same "record what was actually sent"
    pattern as `upsert()`'s own `upserted` list.
    """

    def __init__(
        self,
        *,
        raises: Exception | None = None,
        search_results: list[SearchResult] | None = None,
    ) -> None:
        self._raises = raises
        self._search_results = (
            list(search_results) if search_results is not None else []
        )
        self.ensure_collection_called = False
        self.upserted: list[UpsertedPoint] = []
        self.search_calls: list[list[float]] = []
        self.deleted_source_ids: list[str] = []

    def ensure_collection(self) -> None:
        self.ensure_collection_called = True

    def upsert(
        self,
        *,
        source_type: SourceType,
        source_id: str,
        topic: str | None,
        vector: list[float],
    ) -> None:
        if self._raises is not None:
            raise self._raises

        self.upserted.append(
            UpsertedPoint(
                source_type=source_type,
                source_id=source_id,
                topic=topic,
                vector=vector,
            )
        )

    def search(self, *, vector: list[float], limit: int = 1) -> list[SearchResult]:
        self.search_calls.append(vector)

        if self._raises is not None:
            raise self._raises

        return self._search_results[:limit]

    def delete(self, *, source_ids: list[str]) -> None:
        if self._raises is not None:
            raise self._raises

        self.deleted_source_ids.extend(source_ids)
