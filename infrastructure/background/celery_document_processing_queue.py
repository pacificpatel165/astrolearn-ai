"""CeleryDocumentProcessingQueue — real adapter for Knowledge's
DocumentProcessingQueue port."""

from __future__ import annotations

from kombu.exceptions import OperationalError

from domains.knowledge.src.value_objects.document_id import DocumentId
from infrastructure.exceptions import BackgroundException

from .celery_app import PROCESS_DOCUMENT_TASK_NAME, celery_app


class CeleryDocumentProcessingQueue:
    """Celery-backed implementation of Knowledge's DocumentProcessingQueue
    port (ADR-013 Decision point 4).

    `send_task` by name, not by importing and calling a task function
    directly — the real `ProcessDocument` task doesn't exist until
    Batch 04 (see `celery_app.py`'s own comment on
    `PROCESS_DOCUMENT_TASK_NAME`), so this adapter can be built and used
    a full batch before that task is defined, with nothing to change
    here once it is.
    """

    def enqueue(self, document_id: DocumentId) -> None:
        """Enqueue a ProcessDocument job for the given Document."""
        try:
            celery_app.send_task(PROCESS_DOCUMENT_TASK_NAME, args=[str(document_id)])
        except OperationalError as exc:
            raise BackgroundException(
                f"Failed to enqueue document processing for '{document_id}': {exc}"
            ) from exc
