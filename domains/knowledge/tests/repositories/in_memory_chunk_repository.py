"""In-memory fake implementing ChunkRepository, for tests only.

Not a production adapter — same purpose InMemoryFactRepository serves.
A real SQLAlchemy-backed adapter is Batch 02's job.
"""

from __future__ import annotations

from domains.knowledge.src.aggregates.chunk import Chunk
from domains.knowledge.src.value_objects.chunk_id import ChunkId
from domains.knowledge.src.value_objects.document_id import DocumentId


class InMemoryChunkRepository:
    """Dictionary-backed stand-in for the ChunkRepository port."""

    def __init__(self) -> None:
        self._chunks: dict[ChunkId, Chunk] = {}

    def save_many(self, chunks: list[Chunk]) -> None:
        """Persist a batch of Chunks."""
        for chunk in chunks:
            self._chunks[chunk.id] = chunk

    def find_by_document_id(self, document_id: DocumentId) -> list[Chunk]:
        """Return every Chunk belonging to the given Document, in
        reading order (by sequence_number)."""
        matches = [
            chunk for chunk in self._chunks.values() if chunk.document_id == document_id
        ]
        return sorted(matches, key=lambda chunk: chunk.sequence_number)

    def find_by_id(self, chunk_id: ChunkId) -> Chunk | None:
        """Return the Chunk with the given id, or None if it doesn't
        exist."""
        return self._chunks.get(chunk_id)

    def delete_by_document_id(self, document_id: DocumentId) -> None:
        """Delete every Chunk belonging to the given Document."""
        to_remove = [
            chunk_id
            for chunk_id, chunk in self._chunks.items()
            if chunk.document_id == document_id
        ]
        for chunk_id in to_remove:
            del self._chunks[chunk_id]
