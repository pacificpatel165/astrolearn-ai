"""Document Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.knowledge.src.aggregates.document import Document
from domains.knowledge.src.value_objects.document_id import DocumentId


@runtime_checkable
class DocumentRepository(Protocol):
    """Port for persisting and retrieving Document aggregates.

    `save` (used both to create a new Document and to persist a status
    transition — same "save is upsert" convention FactRepository's own
    `save` already follows), `find_by_id` (the Celery task needs to
    load the Document it was handed an id for), and `find_all` (Batch
    10 — the exact "Admin list uploaded documents screen" this port's
    own docstring used to name as the trigger for adding it; now that
    trigger is real). No `find_by_status`/etc. yet — same "add it when
    something asks for it" discipline FactRepository's own docstring
    follows.
    """

    def save(self, document: Document) -> None:
        """Persist a Document — a new upload, or a status transition on
        an existing one."""
        ...

    def find_by_id(self, document_id: DocumentId) -> Document | None:
        """Return the Document with the given id, or None if it doesn't
        exist."""
        ...

    def find_all(self) -> list[Document]:
        """Return every Document, oldest `created_at` first — same
        ordering convention `FactRepository.find_all` already uses."""
        ...

    def delete(self, document_id: DocumentId) -> None:
        """Permanently remove the Document row with the given id, if
        present. A no-op (not an error) if the row doesn't exist — same
        stance `IdentityRepository.delete`'s own docstring takes.

        Batch 10b: the Admin document-delete action's final step, after
        its Chunks/vectors/raw file have already been cleaned up by the
        caller (`DeleteDocument` use case) — this repository has no
        opinion on that ordering, it only removes this one row.
        """
        ...
