"""Document Aggregate."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from domains.knowledge.src.events import (
    DocumentProcessingFailed,
    DocumentProcessingStarted,
    DocumentReady,
    DocumentUploaded,
)
from domains.knowledge.src.events.domain_event import DomainEvent
from domains.knowledge.src.exceptions import InvalidDocumentStatusTransitionError
from domains.knowledge.src.value_objects import (
    DocumentFormat,
    DocumentId,
    DocumentStatus,
)


class Document:
    """Represents the Document aggregate root — a single uploaded file
    (text/PDF/HTML) moving through ADR-013's processing pipeline:
    `PENDING -> PROCESSING -> READY`, or `-> FAILED` from either state.

    Deliberately holds only what ADR-013 actually named: the raw file's
    MinIO key (not its content — Postgres stores the key, MinIO stores
    the blob), its original format, its status, and the extraction
    output (`title`/`published_at`) once ready. No uploader attribution
    (confirmed out of scope for this slice — same "add it when something
    asks for it" call ADR-009 made for Fact) and no direct reference to
    its Chunks — those are looked up via ChunkRepository.find_by_document_id,
    same reasoning ADR-012 gives for Message not living on Conversation.
    """

    __slots__: Final = (
        "_id",
        "_source_format",
        "_object_key",
        "_status",
        "_title",
        "_published_at",
        "_error_message",
        "_created_at",
        "_domain_events",
    )

    def __init__(
        self,
        *,
        id: DocumentId,
        source_format: DocumentFormat,
        object_key: str,
        status: DocumentStatus,
        created_at: datetime,
        title: str | None = None,
        published_at: datetime | None = None,
        error_message: str | None = None,
    ) -> None:
        """Initialize an existing Document.

        Plain constructor, not `create()` — same split Fact/Identity
        already establish: reconstructing a Document that already
        exists (e.g. loading it from a repository) must never re-fire
        `DocumentUploaded`.
        """
        self._id = id
        self._source_format = source_format
        self._object_key = object_key
        self._status = status
        self._title = title
        self._published_at = published_at
        self._error_message = error_message
        self._created_at = created_at
        self._domain_events: list[DomainEvent] = []

    @classmethod
    def create(
        cls,
        *,
        source_format: DocumentFormat,
        object_key: str,
        id: DocumentId | None = None,
    ) -> "Document":
        """Create a newly uploaded Document.

        Always starts PENDING — the raw file is already in MinIO by the
        time this is called (Batch 03's upload endpoint stores it first,
        then creates the Document), so there is no "uploading" state to
        represent here, only "uploaded, not yet processed."

        `id` is optional and defaults to a fresh `DocumentId.new()`, same
        as every other aggregate's `create()` in this codebase — but
        Batch 03's upload use case needs the id *before* the Document
        exists, to name the MinIO object key it stores the raw file
        under (ADR-013: "keyed by Document.id"). Passing one in here is
        the confirmed way to do that (AskUserQuestion, 2026-08-24) rather
        than decoupling the MinIO key from the id entirely. Every
        existing caller that omits `id` gets the exact same behavior as
        before this parameter existed.
        """
        document = cls(
            id=id if id is not None else DocumentId.new(),
            source_format=source_format,
            object_key=object_key,
            status=DocumentStatus.PENDING,
            created_at=datetime.now(UTC),
        )

        document._record_event(
            DocumentUploaded(
                document_id=document.id, source_format=document.source_format
            )
        )

        return document

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> DocumentId:
        """Return the document's identifier."""
        return self._id

    @property
    def source_format(self) -> DocumentFormat:
        """Return the format of the originally uploaded file."""
        return self._source_format

    @property
    def object_key(self) -> str:
        """Return the MinIO object key the raw file is stored under."""
        return self._object_key

    @property
    def status(self) -> DocumentStatus:
        """Return the document's current lifecycle status."""
        return self._status

    @property
    def title(self) -> str | None:
        """Return the extracted title, set once processing reaches READY."""
        return self._title

    @property
    def published_at(self) -> datetime | None:
        """Return the extracted publish date, set once processing reaches
        READY. May remain None even when READY — not every source
        exposes one (ADR-013's converged extraction shape allows it)."""
        return self._published_at

    @property
    def error_message(self) -> str | None:
        """Return why processing failed, set only when status is FAILED."""
        return self._error_message

    @property
    def created_at(self) -> datetime:
        """Return when this document was uploaded."""
        return self._created_at

    # ------------------------------------------------------------------
    # State management
    # ------------------------------------------------------------------

    def mark_processing(self) -> None:
        """Move PENDING -> PROCESSING.

        Only valid from PENDING — the Celery task (Batch 04) calls this
        exactly once, right before extraction starts.
        """
        if self._status != DocumentStatus.PENDING:
            raise InvalidDocumentStatusTransitionError(
                f"Cannot mark Document '{self._id}' as PROCESSING from "
                f"status {self._status}; only PENDING may transition to "
                f"PROCESSING."
            )

        self._status = DocumentStatus.PROCESSING
        self._record_event(DocumentProcessingStarted(document_id=self._id))

    def mark_ready(self, *, title: str | None, published_at: datetime | None) -> None:
        """Move PROCESSING -> READY, storing the extraction output.

        Only valid from PROCESSING — extraction/chunking must have
        actually run (via mark_processing()) before a Document can be
        considered ready.
        """
        if self._status != DocumentStatus.PROCESSING:
            raise InvalidDocumentStatusTransitionError(
                f"Cannot mark Document '{self._id}' as READY from status "
                f"{self._status}; only PROCESSING may transition to READY."
            )

        self._status = DocumentStatus.READY
        self._title = title
        self._published_at = published_at
        self._record_event(DocumentReady(document_id=self._id))

    def mark_failed(self, *, error_message: str) -> None:
        """Move PENDING or PROCESSING -> FAILED, storing why.

        Valid from either PENDING (e.g. the raw file turned out to be
        unreadable before extraction even started) or PROCESSING (e.g.
        extraction/chunking itself raised). Not valid from READY or
        FAILED — a Document that already succeeded or already failed
        does not fail again.
        """
        if self._status not in (DocumentStatus.PENDING, DocumentStatus.PROCESSING):
            raise InvalidDocumentStatusTransitionError(
                f"Cannot mark Document '{self._id}' as FAILED from status "
                f"{self._status}; only PENDING or PROCESSING may transition "
                f"to FAILED."
            )

        self._status = DocumentStatus.FAILED
        self._error_message = error_message
        self._record_event(
            DocumentProcessingFailed(document_id=self._id, error_message=error_message)
        )

    # ------------------------------------------------------------------
    # Domain events
    # ------------------------------------------------------------------

    def _record_event(self, event: DomainEvent) -> None:
        """Record a domain event produced by this aggregate.

        Same accumulate-then-drain pattern as Fact/Identity's own
        aggregates.
        """
        self._domain_events.append(event)

    def pull_domain_events(self) -> list[DomainEvent]:
        """Return and clear all domain events recorded since the last pull."""
        events = self._domain_events
        self._domain_events = []
        return events

    # ------------------------------------------------------------------
    # Equality
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        """Compare Documents by identity, not by value — same convention
        every other aggregate in this codebase follows."""
        if not isinstance(other, Document):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on DocumentId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"Document(id={self.id!r}, status={self.status!r})"
