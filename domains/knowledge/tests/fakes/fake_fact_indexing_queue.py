"""In-memory fake implementing FactIndexingQueue, for tests only.

Not a production adapter — same purpose `FakeDocumentProcessingQueue`
serves.
"""

from __future__ import annotations

from domains.knowledge.src.value_objects.fact_id import FactId


class FakeFactIndexingQueue:
    """List-backed stand-in for the FactIndexingQueue port.

    Records every `enqueue` call (`enqueued`) so a test can assert
    indexing was actually requested, without a real Celery/Redis.
    """

    def __init__(self) -> None:
        self.enqueued: list[FactId] = []

    def enqueue(self, fact_id: FactId) -> None:
        self.enqueued.append(fact_id)
