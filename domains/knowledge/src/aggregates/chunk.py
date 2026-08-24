"""Chunk Aggregate."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from domains.knowledge.src.value_objects import ChunkContent, ChunkId, DocumentId


class Chunk:
    """Represents the Chunk aggregate root — one ~500-token slice of a
    Document's extracted body_text (ADR-013 Decision point 2).

    A separate aggregate from Document, not an entity embedded in it —
    confirmed design call, same reasoning ADR-012 gives for Message not
    living embedded on Conversation: the number of Chunks per Document
    is open-ended (an arbitrary-length article chunked at ~500 tokens),
    the exact trigger ADR-012 named for normalizing instead of
    embedding.

    No domain event fired on create() — Chunks are produced in bulk by
    Batch 04's processing step (dozens at once for one Document), and
    the meaningful signal something downstream would react to is the
    parent Document's own `DocumentReady` event once the whole set
    exists, not one event per Chunk.
    """

    __slots__: Final = (
        "_id",
        "_document_id",
        "_sequence_number",
        "_content",
        "_created_at",
    )

    def __init__(
        self,
        *,
        id: ChunkId,
        document_id: DocumentId,
        sequence_number: int,
        content: ChunkContent,
        created_at: datetime,
    ) -> None:
        """Initialize an existing Chunk.

        Plain constructor, not `create()` — same split Document/Fact
        already establish, kept here for consistency even though (unlike
        those two) `create()` fires no event; reconstructing a Chunk
        from a repository should still go through this constructor, not
        `create()`, so the two remain distinguishable call sites.
        """
        self._id = id
        self._document_id = document_id
        self._sequence_number = sequence_number
        self._content = content
        self._created_at = created_at

    @classmethod
    def create(
        cls, *, document_id: DocumentId, sequence_number: int, content: ChunkContent
    ) -> "Chunk":
        """Create a new Chunk belonging to the given Document."""
        return cls(
            id=ChunkId.new(),
            document_id=document_id,
            sequence_number=sequence_number,
            content=content,
            created_at=datetime.now(UTC),
        )

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> ChunkId:
        """Return the chunk's identifier."""
        return self._id

    @property
    def document_id(self) -> DocumentId:
        """Return the identifier of the Document this chunk belongs to."""
        return self._document_id

    @property
    def sequence_number(self) -> int:
        """Return this chunk's position within its Document (0-indexed),
        so the original reading order can be reconstructed."""
        return self._sequence_number

    @property
    def content(self) -> ChunkContent:
        """Return the chunk's text content."""
        return self._content

    @property
    def created_at(self) -> datetime:
        """Return when this chunk was created."""
        return self._created_at

    # ------------------------------------------------------------------
    # Equality
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        """Compare Chunks by identity, not by value — same convention
        every other aggregate in this codebase follows."""
        if not isinstance(other, Chunk):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on ChunkId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"Chunk(id={self.id!r}, document_id={self.document_id!r}, "
            f"sequence_number={self.sequence_number})"
        )
