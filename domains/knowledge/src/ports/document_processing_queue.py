"""Document Processing Queue Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.knowledge.src.value_objects.document_id import DocumentId


@runtime_checkable
class DocumentProcessingQueue(Protocol):
    """Port for asking the background processing system (Celery, per
    ADR-013 Decision point 4) to process a just-uploaded Document.

    Named `ports/`, same reasoning as `ObjectStorage` above — enqueuing a
    job persists no domain state, it's an outbound call to an external
    system (Redis, via Celery).

    One method, task-specific rather than a generic "enqueue any task"
    shape — this project doesn't have (and doesn't need, at this scale)
    a general message-passing abstraction; `CeleryDocumentProcessingQueue`
    (infrastructure/background/, Batch 03) is the real adapter, calling
    `celery_app.send_task` under the reserved task name Batch 04's real
    `ProcessDocument` task will register itself under. No worker
    consumes this yet (docker-compose.yml has no `worker` service until
    Batch 04) — the message waits in Redis until one does.
    """

    def enqueue(self, document_id: DocumentId) -> None:
        """Ask the background processing system to process the given
        Document.

        Raises:
            BackgroundException: If the broker is unreachable or the
                enqueue call fails for any reason.
        """
        ...
