"""DocumentUploaded Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.knowledge.src.value_objects.document_format import DocumentFormat
from domains.knowledge.src.value_objects.document_id import DocumentId


@dataclass(frozen=True, slots=True)
class DocumentUploaded:
    """Published when a new Document is created (raw file already stored
    in MinIO, status starts PENDING) — see Document.create()."""

    document_id: DocumentId
    source_format: DocumentFormat
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
