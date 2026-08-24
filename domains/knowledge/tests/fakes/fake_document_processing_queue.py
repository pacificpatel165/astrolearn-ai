"""In-memory fake implementing DocumentProcessingQueue, for tests only.

Not a production adapter — same purpose `FakeObjectStorage` serves.
"""

from __future__ import annotations

from domains.knowledge.src.value_objects.document_id import DocumentId


class FakeDocumentProcessingQueue:
    """List-backed stand-in for the DocumentProcessingQueue port.

    Records every `enqueue` call (`enqueued`) so a test can assert
    processing was actually requested, without a real Celery/Redis.
    """

    def __init__(self) -> None:
        self.enqueued: list[DocumentId] = []

    def enqueue(self, document_id: DocumentId) -> None:
        self.enqueued.append(document_id)
