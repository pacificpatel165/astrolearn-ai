"""Document Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.knowledge.src.aggregates.document import Document
from domains.knowledge.src.value_objects.document_id import DocumentId


@runtime_checkable
class DocumentRepository(Protocol):
    """Port for persisting and retrieving Document aggregates.

    Two operations — the minimum this batch's domain layer actually
    needs: `save` (used both to create a new Document and to persist a
    status transition — same "save is upsert" convention FactRepository's
    own `save` already follows) and `find_by_id` (the Celery task in
    Batch 04 needs to load the Document it was handed an id for). No
    `find_all`/`find_by_status`/etc. yet — same "add it when something
    asks for it" discipline FactRepository's own docstring follows;
    those belong to whichever later batch's use case actually needs them
    (e.g. an Admin "list uploaded documents" screen).
    """

    def save(self, document: Document) -> None:
        """Persist a Document — a new upload, or a status transition on
        an existing one."""
        ...

    def find_by_id(self, document_id: DocumentId) -> Document | None:
        """Return the Document with the given id, or None if it doesn't
        exist."""
        ...
