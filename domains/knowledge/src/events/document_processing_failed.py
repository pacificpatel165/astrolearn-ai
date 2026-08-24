"""DocumentProcessingFailed Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.knowledge.src.value_objects.document_id import DocumentId


@dataclass(frozen=True, slots=True)
class DocumentProcessingFailed:
    """Published when a Document moves to FAILED from either PENDING or
    PROCESSING — see Document.mark_failed(). Carries the same
    error_message stored on the aggregate, so a listener doesn't need to
    re-fetch the Document just to know why."""

    document_id: DocumentId
    error_message: str
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
