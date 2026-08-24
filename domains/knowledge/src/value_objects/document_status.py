"""
DocumentStatus Value Object.

Represents the lifecycle state of a Document aggregate.
"""

from __future__ import annotations

from enum import StrEnum


class DocumentStatus(StrEnum):
    """Represents the lifecycle state of a Document, per ADR-013 Decision
    point 4: `pending -> processing -> ready`, or `-> failed` from either
    of the first two states.

    Same StrEnum shape as Identity's IdentityStatus — Document's own
    state machine lives on the aggregate (`Document.mark_processing()` /
    `mark_ready()` / `mark_failed()`), not here; this value object is
    just the closed set of states.

    Attributes:
        PENDING:
            Document has been uploaded (raw file stored in MinIO) but
            processing has not started.

        PROCESSING:
            The Celery ProcessDocument task (Batch 04) has picked up
            this Document and is extracting/chunking it.

        READY:
            Extraction and chunking completed successfully — title/
            published_at are set, and Chunks exist for this Document.

        FAILED:
            Processing failed at some step — error_message is set,
            explaining why.
    """

    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    READY = "READY"
    FAILED = "FAILED"

    def __str__(self) -> str:
        """Return the status as a string."""
        return self.value
