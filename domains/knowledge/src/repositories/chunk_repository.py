"""Chunk Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.knowledge.src.aggregates.chunk import Chunk
from domains.knowledge.src.value_objects.document_id import DocumentId


@runtime_checkable
class ChunkRepository(Protocol):
    """Port for persisting and retrieving Chunk aggregates.

    `save_many`, not `save` — Batch 04's processing step always produces
    a whole Document's worth of Chunks at once (chunking splits the full
    body_text in one pass), never a single Chunk in isolation, so the
    port matches that real call shape rather than forcing a loop of
    single-item saves at the call site. `find_by_document_id` is the
    matching read — the only lookup shape any known use case needs so
    far (AI Intelligence embedding a Document's Chunks, Batch 05;
    surfacing them in a chat answer's provenance, Batch 06/07).
    """

    def save_many(self, chunks: list[Chunk]) -> None:
        """Persist a batch of Chunks, typically a whole Document's worth
        produced by one chunking pass."""
        ...

    def find_by_document_id(self, document_id: DocumentId) -> list[Chunk]:
        """Return every Chunk belonging to the given Document, in
        reading order (by sequence_number)."""
        ...
