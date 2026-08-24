"""ProcessDocument Use Case — apps/knowledge's Application layer.

Knowledge Batch-04 (ADR-013 Decision points 1-4): extraction, chunking,
and the Document.status transitions that make Batch-03's PENDING
Documents actually finish processing. Per ADR-003, the Celery task
wrapper (infrastructure/background/process_document_task.py) that calls
this use case contains no business logic itself — everything here does.
"""

from __future__ import annotations

from dataclasses import dataclass

import tiktoken

from domains.knowledge.src.aggregates import Chunk, Document
from domains.knowledge.src.events import DomainEvent
from domains.knowledge.src.exceptions import (
    DocumentNotFoundError,
    InvalidChunkContentError,
)
from domains.knowledge.src.ports import DocumentExtractor, ObjectStorage
from domains.knowledge.src.repositories import ChunkRepository, DocumentRepository
from domains.knowledge.src.value_objects import ChunkContent, DocumentId
from infrastructure.exceptions import ExtractionException, ObjectStorageException

# ADR-013 Decision point 2: ~500 tokens per chunk, 50-100 token overlap
# — 75 is the midpoint. `cl100k_base` chosen via AskUserQuestion,
# 2026-08-24 (real tokenizer over a word-count proxy) — see
# pyproject.toml's own comment on why this doesn't need to match
# sentence-transformers' internal tokenizer to be useful here.
_CHUNK_SIZE_TOKENS = 500
_CHUNK_OVERLAP_TOKENS = 75

# `documents.error_message` is `String(1000)` — truncate defensively so
# a long exception message never turns a real processing failure into a
# confusing secondary Postgres "value too long" failure instead.
_MAX_ERROR_MESSAGE_LENGTH = 1000

_encoding = tiktoken.get_encoding("cl100k_base")


def chunk_text(
    text: str,
    *,
    chunk_size_tokens: int = _CHUNK_SIZE_TOKENS,
    overlap_tokens: int = _CHUNK_OVERLAP_TOKENS,
) -> list[str]:
    """Split `text` into overlapping ~`chunk_size_tokens`-token windows.

    Returns `[]` for empty/whitespace-only text — the caller decides
    what an empty result means (ProcessDocument treats it as a
    processing failure, per ADR-013's "should fail loudly"), this
    function just doesn't manufacture a chunk out of nothing.

    Sliding window, not sentence/paragraph-aware splitting — same
    "prove the simplest thing first" discipline this project applies
    elsewhere; a smarter boundary-aware chunker is a real future
    improvement (ADR-013's own Review section), not this batch's scope.
    """
    stripped = text.strip()
    if not stripped:
        return []

    tokens = _encoding.encode(stripped)
    chunks: list[str] = []
    start = 0

    while start < len(tokens):
        end = start + chunk_size_tokens
        window = tokens[start:end]
        chunks.append(_encoding.decode(window))

        if end >= len(tokens):
            break

        start = end - overlap_tokens

    return chunks


@dataclass(frozen=True, slots=True)
class ProcessDocumentRequest:
    """Input for the Process Document use case."""

    document_id: DocumentId


@dataclass(frozen=True, slots=True)
class ProcessDocumentResult:
    """Output for the Process Document use case.

    `chunks` is empty on a failed run (extraction error, unreachable
    object storage, or no extractable text) — `document.status` is the
    authoritative signal either way, same as `document.error_message`
    for *why*.
    """

    document: Document
    chunks: list[Chunk]
    events: list[DomainEvent]


class ProcessDocument:
    """Orchestrates Process Document — start to finish.

    Order, and why it can't be reordered: `mark_processing()` is saved
    *before* extraction starts, so a Document's status reflects reality
    even if the worker crashes mid-extraction (it stays PROCESSING, not
    silently PENDING forever). Extraction/chunking/chunk-save all happen
    inside one try/except — any of `ObjectStorageException`,
    `ExtractionException`, or `InvalidChunkContentError` (the last one
    defensive: real-world token-to-character decoding should never
    exceed `ChunkContent.MAX_LENGTH`, but this catches it instead of
    crashing the task if it somehow does) transitions the Document to
    FAILED with that exception's message, rather than leaving it stuck
    in PROCESSING. A genuinely unexpected bug (not one of those three)
    is deliberately NOT caught here — it propagates to the Celery task,
    which fails at the broker level; the Document is left PROCESSING in
    that case, visible as a real, non-silent failure mode (Celery's own
    task failure log), not hidden by a blanket except.
    """

    def __init__(
        self,
        *,
        document_repository: DocumentRepository,
        chunk_repository: ChunkRepository,
        object_storage: ObjectStorage,
        document_extractor: DocumentExtractor,
    ) -> None:
        """Initialize with the ports this use case depends on."""
        self._document_repository = document_repository
        self._chunk_repository = chunk_repository
        self._object_storage = object_storage
        self._document_extractor = document_extractor

    def execute(self, request: ProcessDocumentRequest) -> ProcessDocumentResult:
        """Process a pending Document: extract, chunk, and transition
        its status to READY or FAILED."""

        document = self._document_repository.find_by_id(request.document_id)

        if document is None:
            raise DocumentNotFoundError(
                f"No Document found for id '{request.document_id}'."
            )

        document.mark_processing()
        self._document_repository.save(document)

        chunks: list[Chunk] = []

        try:
            raw_bytes = self._object_storage.get_object(document.object_key)
            extracted = self._document_extractor.extract(
                raw_bytes, document.source_format
            )

            if not extracted.body_text.strip():
                raise ExtractionException("No extractable text content found.")

            chunk_texts = chunk_text(extracted.body_text)
            chunks = [
                Chunk.create(
                    document_id=document.id,
                    sequence_number=index,
                    content=ChunkContent.from_string(piece),
                )
                for index, piece in enumerate(chunk_texts)
            ]
            self._chunk_repository.save_many(chunks)

            document.mark_ready(
                title=extracted.title, published_at=extracted.published_at
            )
        except (
            ObjectStorageException,
            ExtractionException,
            InvalidChunkContentError,
        ) as exc:
            document.mark_failed(error_message=str(exc)[:_MAX_ERROR_MESSAGE_LENGTH])
            chunks = []

        self._document_repository.save(document)

        events = document.pull_domain_events()

        return ProcessDocumentResult(document=document, chunks=chunks, events=events)
