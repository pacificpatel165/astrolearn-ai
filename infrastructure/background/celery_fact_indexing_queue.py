"""CeleryFactIndexingQueue — real adapter for Knowledge's
FactIndexingQueue port."""

from __future__ import annotations

from kombu.exceptions import OperationalError

from domains.knowledge.src.value_objects.fact_id import FactId
from infrastructure.exceptions import BackgroundException

from .celery_app import INDEX_FACT_TASK_NAME, celery_app


class CeleryFactIndexingQueue:
    """Celery-backed implementation of Knowledge's FactIndexingQueue
    port (Batch 05).

    Same `send_task`-by-name shape `CeleryDocumentProcessingQueue`
    already uses, for the same reason — this adapter can be built and
    used before `index_fact_task.py`'s real task is registered, with
    nothing to change here once it is.
    """

    def enqueue(self, fact_id: FactId) -> None:
        """Enqueue an IndexFact job for the given Fact."""
        try:
            celery_app.send_task(INDEX_FACT_TASK_NAME, args=[str(fact_id)])
        except OperationalError as exc:
            raise BackgroundException(
                f"Failed to enqueue fact indexing for '{fact_id}': {exc}"
            ) from exc
