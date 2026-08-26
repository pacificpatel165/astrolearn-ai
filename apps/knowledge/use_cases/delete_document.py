"""DeleteDocument Use Case — apps/knowledge's Application layer.

Batch 10b: the Admin document-upload GUI's own follow-up request
(Prashant, live-testing Batch 10) — an Admin who can upload a Document
must also be able to remove one, especially a PENDING one stuck
because processing never started. Confirmed via AskUserQuestion: full
cascade cleanup (Chunks + their Qdrant vectors + the raw MinIO file),
not just the Document row, and allowed from any status — including
PROCESSING, since the PENDING documents that prompted this batch
suggest processing sometimes never starts at all, and a status guard
would only complicate the common case for a rare one.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.ai_intelligence.src.ports import VectorStore
from domains.knowledge.src.exceptions import DocumentNotFoundError
from domains.knowledge.src.ports import ObjectStorage
from domains.knowledge.src.repositories import ChunkRepository, DocumentRepository
from domains.knowledge.src.value_objects import DocumentId


@dataclass(frozen=True, slots=True)
class DeleteDocumentRequest:
    """Input for the Delete Document use case."""

    document_id: str


class DeleteDocument:
    """Permanently removes a Document and everything derived from it.

    No `*Result` dataclass, same reasoning `DeleteIdentity`'s own
    docstring gives — there's no aggregate left to hand back once this
    succeeds, and no domain event either (deletion isn't a state
    transition `Document` itself records).

    Cleanup order is deliberate, dependents-first: Qdrant vectors, then
    Chunk rows, then the raw MinIO file, then the Document row itself
    last. If any step fails partway, the Document row still exists
    afterward — a retryable, visible state — rather than a Document
    already gone while its Chunks/vectors/file linger with nothing left
    to point at them.
    """

    def __init__(
        self,
        *,
        document_repository: DocumentRepository,
        chunk_repository: ChunkRepository,
        object_storage: ObjectStorage,
        vector_store: VectorStore,
    ) -> None:
        """Initialize with the ports this use case depends on."""
        self._document_repository = document_repository
        self._chunk_repository = chunk_repository
        self._object_storage = object_storage
        self._vector_store = vector_store

    def execute(self, request: DeleteDocumentRequest) -> None:
        """Delete the Document with the given id, and everything
        derived from it.

        Raises:
            DocumentNotFoundError: No Document exists with this id.
        """
        document_id = DocumentId.from_string(request.document_id)

        document = self._document_repository.find_by_id(document_id)

        if document is None:
            raise DocumentNotFoundError(f"No Document found with id '{document_id}'.")

        chunks = self._chunk_repository.find_by_document_id(document_id)
        chunk_ids = [str(chunk.id) for chunk in chunks]

        if chunk_ids:
            self._vector_store.delete(source_ids=chunk_ids)

        self._chunk_repository.delete_by_document_id(document_id)
        self._object_storage.delete_object(document.object_key)
        self._document_repository.delete(document_id)
