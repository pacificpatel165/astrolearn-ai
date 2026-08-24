"""DocumentProcessingStarted Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.knowledge.src.value_objects.document_id import DocumentId


@dataclass(frozen=True, slots=True)
class DocumentProcessingStarted:
    """Published when a Document moves PENDING -> PROCESSING — see
    Document.mark_processing()."""

    document_id: DocumentId
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
