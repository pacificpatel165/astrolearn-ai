"""DocumentReady Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.knowledge.src.value_objects.document_id import DocumentId


@dataclass(frozen=True, slots=True)
class DocumentReady:
    """Published when a Document moves PROCESSING -> READY — extraction
    and chunking succeeded. See Document.mark_ready().

    Deliberately the one event fired for the whole processing step, not
    one per Chunk created alongside it — same reasoning ADR-013 gives
    for why Chunk.create() itself fires nothing: this is the meaningful
    signal something downstream (e.g. AI Intelligence's embedding step,
    Batch 05) would actually react to.
    """

    document_id: DocumentId
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
