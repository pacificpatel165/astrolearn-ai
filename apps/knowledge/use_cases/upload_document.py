"""UploadDocument Use Case — apps/knowledge's Application layer.

Knowledge Batch-03 (ADR-013 Decision point 4): the first real vertical
slice of the Document/Chunk pipeline — "validates and stores the raw
file in MinIO, creates a Document row with status=pending, enqueues a
Celery task."
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.knowledge.src.aggregates import Document
from domains.knowledge.src.events import DomainEvent
from domains.knowledge.src.exceptions import UnsupportedDocumentFormatError
from domains.knowledge.src.ports import DocumentProcessingQueue, ObjectStorage
from domains.knowledge.src.repositories import DocumentRepository
from domains.knowledge.src.value_objects import DocumentFormat, DocumentId

# Extension -> DocumentFormat, the only mapping ADR-013 names (Decision
# point 1: TEXT/PDF/HTML). Content-Type sniffing was considered and
# rejected — browsers/clients are inconsistent about what Content-Type
# they send for a given file, while the extension the Admin themselves
# chose when naming the file is the more reliable signal at upload time.
_FORMAT_BY_EXTENSION: dict[str, DocumentFormat] = {
    ".txt": DocumentFormat.TEXT,
    ".pdf": DocumentFormat.PDF,
    ".html": DocumentFormat.HTML,
    ".htm": DocumentFormat.HTML,
}

# Content-Type stored alongside the raw bytes in MinIO — informational
# for anything that browses the bucket directly (e.g. the MinIO
# console), not re-derived or trusted for anything this use case itself
# decides.
_CONTENT_TYPE_BY_FORMAT: dict[DocumentFormat, str] = {
    DocumentFormat.TEXT: "text/plain",
    DocumentFormat.PDF: "application/pdf",
    DocumentFormat.HTML: "text/html",
}


@dataclass(frozen=True, slots=True)
class UploadDocumentRequest:
    """Input for the Upload Document use case.

    `filename` is the only source of format detection (see
    `_FORMAT_BY_EXTENSION` above) — `content` is the raw file bytes
    exactly as uploaded, unvalidated beyond "the extension is
    supported"; real content validation (is this actually parseable
    HTML/a valid PDF/etc.) is Batch 04's extraction step's job, not
    this use case's.
    """

    filename: str
    content: bytes


@dataclass(frozen=True, slots=True)
class UploadDocumentResult:
    """Output for the Upload Document use case.

    Carries the domain events produced alongside the Document itself,
    same reasoning `AddFactResult` gives.
    """

    document: Document
    events: list[DomainEvent]


def _resolve_format(filename: str) -> DocumentFormat:
    """Map an uploaded filename's extension to a DocumentFormat.

    Raises:
        UnsupportedDocumentFormatError: If the extension isn't one of
            ADR-013's three supported formats.
    """
    _, _, extension = filename.rpartition(".")
    normalized = f".{extension.lower()}" if extension else ""

    document_format = _FORMAT_BY_EXTENSION.get(normalized)

    if document_format is None:
        raise UnsupportedDocumentFormatError(
            f"'{filename}' has an unsupported extension. Supported: "
            f"{', '.join(sorted(_FORMAT_BY_EXTENSION))}."
        )

    return document_format


class UploadDocument:
    """Orchestrates Upload Document — start to finish.

    Order matters and follows ADR-013 exactly: resolve the format,
    generate the Document's id up front (Batch 03's confirmed design —
    see `Document.create`'s own docstring for why), store the raw file
    in MinIO keyed by that id, create the Document aggregate, persist
    it, then enqueue processing. If the MinIO write succeeds but the
    later Document save or enqueue fails, the object is orphaned in
    MinIO — an accepted gap for this batch (no compensating
    transaction/saga), not a silent one.
    """

    def __init__(
        self,
        *,
        object_storage: ObjectStorage,
        document_repository: DocumentRepository,
        processing_queue: DocumentProcessingQueue,
    ) -> None:
        """Initialize with the ports this use case depends on."""
        self._object_storage = object_storage
        self._document_repository = document_repository
        self._processing_queue = processing_queue

    def execute(self, request: UploadDocumentRequest) -> UploadDocumentResult:
        """Upload a new Document: store the raw file, create the
        Document, enqueue processing."""

        source_format = _resolve_format(request.filename)
        document_id = DocumentId.new()
        extension = "." + request.filename.rpartition(".")[2].lower()
        object_key = f"documents/{document_id}{extension}"

        self._object_storage.put_object(
            object_key,
            request.content,
            content_type=_CONTENT_TYPE_BY_FORMAT[source_format],
        )

        document = Document.create(
            id=document_id,
            source_format=source_format,
            object_key=object_key,
            original_filename=request.filename,
        )

        self._document_repository.save(document)

        self._processing_queue.enqueue(document.id)

        events = document.pull_domain_events()

        return UploadDocumentResult(document=document, events=events)
