"""In-memory fake implementing VectorStore, for tests only.

Not a production adapter — same purpose every other fake in this
codebase serves: proves the port's contract is usable, and lets
use-case tests run without a real Qdrant instance.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.ai_intelligence.src.ports.vector_store import SourceType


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
    `raises` switches `upsert()` to raise instead, for failure-handling
    tests.
    """

    def __init__(self, *, raises: Exception | None = None) -> None:
        self._raises = raises
        self.ensure_collection_called = False
        self.upserted: list[UpsertedPoint] = []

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
