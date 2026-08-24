"""Mapping between the Chunk aggregate and its ORM row shape.

Same one-file-knows-both-shapes convention `fact_mapper.py`/
`document_mapper.py` established.
"""

from __future__ import annotations

from domains.knowledge.src.aggregates.chunk import Chunk
from domains.knowledge.src.value_objects import ChunkContent, ChunkId, DocumentId

from .models.chunk_model import ChunkModel


def to_model(chunk: Chunk) -> ChunkModel:
    """Build a brand-new ORM row from a Chunk aggregate (for inserts)."""
    return ChunkModel(
        id=chunk.id.value,
        document_id=chunk.document_id.value,
        sequence_number=chunk.sequence_number,
        content=chunk.content.value,
        created_at=chunk.created_at,
    )


def to_domain(model: ChunkModel) -> Chunk:
    """Reconstruct a Chunk aggregate from an ORM row.

    Uses `Chunk.__init__` directly, not `Chunk.create()` — same
    reasoning `document_mapper.to_domain`/`fact_mapper.to_domain` give,
    even though `Chunk.create()` itself fires no event to accidentally
    re-fire; kept consistent so every mapper in this file follows the
    same rule without a reader needing to check whether it matters for
    this particular aggregate.
    """
    return Chunk(
        id=ChunkId(model.id),
        document_id=DocumentId(model.document_id),
        sequence_number=model.sequence_number,
        content=ChunkContent.from_string(model.content),
        created_at=model.created_at,
    )
