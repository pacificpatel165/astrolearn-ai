"""Document Extractor Port."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

from domains.knowledge.src.value_objects.document_format import DocumentFormat


@dataclass(frozen=True, slots=True)
class ExtractedDocument:
    """The converged extraction shape ADR-013 Decision point 1 commits
    to — one shape regardless of source format, so chunking never needs
    a format-specific branch.

    `body_text` is what gets chunked. `title`/`published_at` are best-
    effort — genuinely `None` for plain text (nothing to extract them
    from) and possibly `None` even for PDF/HTML if the source file has
    no metadata to find. An empty `body_text` is not this dataclass's
    concern to reject — `ProcessDocument` decides what an empty
    extraction means (ADR-013: "should fail loudly").
    """

    title: str | None
    published_at: datetime | None
    body_text: str


@runtime_checkable
class DocumentExtractor(Protocol):
    """Port for converting a Document's raw uploaded bytes into
    ADR-013's converged extraction shape.

    Named `ports/`, same reasoning as `ObjectStorage`/
    `DocumentProcessingQueue` — extraction persists no domain state,
    it's a computation over external input (and, for PDF/HTML, driven
    by external libraries: `pypdf`/`trafilatura`).

    One method — `MultiFormatDocumentExtractor`
    (infrastructure/extraction/, Batch 04) is the real adapter,
    dispatching internally by `source_format` (TEXT as-is, PDF via
    `pypdf`, HTML via `trafilatura`, per ADR-013 Decision point 1); a
    fake for tests returns canned `ExtractedDocument` values with no
    real parsing.
    """

    def extract(
        self, content: bytes, source_format: DocumentFormat
    ) -> ExtractedDocument:
        """Extract title/published_at/body_text from raw file bytes.

        Raises:
            ExtractionException: If the content cannot be parsed at all
                for its declared format (e.g. bytes that aren't a valid
                PDF). An empty-but-parseable result (e.g. a PDF with no
                text layer) is not an error here — it's a valid,
                near-empty `ExtractedDocument`.
        """
        ...
