"""In-memory fake implementing DocumentRepository, for tests only.

Not a production adapter — same purpose InMemoryFactRepository serves.
A real SQLAlchemy-backed adapter is Batch 02's job.
"""

from __future__ import annotations

from domains.knowledge.src.aggregates.document import Document
from domains.knowledge.src.value_objects.document_id import DocumentId


class InMemoryDocumentRepository:
    """Dictionary-backed stand-in for the DocumentRepository port."""

    def __init__(self) -> None:
        self._documents: dict[DocumentId, Document] = {}

    def save(self, document: Document) -> None:
        """Persist a Document — a new upload, or a status transition."""
        self._documents[document.id] = document

    def find_by_id(self, document_id: DocumentId) -> Document | None:
        """Return the Document with the given id, or None if it doesn't
        exist."""
        return self._documents.get(document_id)

    def find_all(self) -> list[Document]:
        """Return every Document, oldest `created_at` first — same
        ordering convention `InMemoryFactRepository.find_all` uses."""
        return sorted(
            self._documents.values(), key=lambda document: document.created_at
        )

    def delete(self, document_id: DocumentId) -> None:
        """Remove the Document with the given id, if present. A no-op
        if it doesn't exist."""
        self._documents.pop(document_id, None)
