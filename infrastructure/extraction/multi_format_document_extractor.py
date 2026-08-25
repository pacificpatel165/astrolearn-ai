"""MultiFormatDocumentExtractor — real adapter for Knowledge's
DocumentExtractor port (ADR-013 Decision point 1)."""

from __future__ import annotations

import io
import json
from datetime import UTC, datetime

import trafilatura
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from domains.knowledge.src.ports.document_extractor import ExtractedDocument
from domains.knowledge.src.value_objects.document_format import DocumentFormat
from infrastructure.exceptions import ExtractionException


class MultiFormatDocumentExtractor:
    """Converts a Document's raw uploaded bytes into ADR-013's converged
    `ExtractedDocument` shape, dispatching internally by `source_format`
    — one class, not one adapter per format, since the port itself
    (`extract(content, source_format)`) already carries the format as a
    parameter; splitting this into three classes behind the same port
    would just move the dispatch to composition.py for no benefit.

    - **TEXT**: decoded as-is (UTF-8, replacing undecodable bytes rather
      than raising — a malformed-but-present text file should still
      produce *something* to chunk, not hard-fail at this layer).
    - **PDF**: `pypdf.PdfReader`, page text joined with blank lines.
      `title`/`published_at` come from the PDF's own metadata when
      present (`/Title`, `/CreationDate`) — best-effort, `None` when
      absent, never re-derived from the extracted text.
    - **HTML**: `trafilatura.extract(..., output_format="json")` — the
      real NASA page's JSON-LD `Article` schema is exactly what
      trafilatura's own metadata extraction is built to find (ADR-013's
      own Rationale section). A `None` result (trafilatura found no
      real article content) is a valid, near-empty `ExtractedDocument`,
      not an `ExtractionException` — see that exception's own docstring
      for the distinction.
    """

    def extract(
        self, content: bytes, source_format: DocumentFormat
    ) -> ExtractedDocument:
        if source_format is DocumentFormat.TEXT:
            return self._extract_text(content)

        if source_format is DocumentFormat.PDF:
            return self._extract_pdf(content)

        return self._extract_html(content)

    def _extract_text(self, content: bytes) -> ExtractedDocument:
        body_text = content.decode("utf-8", errors="replace")

        return ExtractedDocument(title=None, published_at=None, body_text=body_text)

    def _extract_pdf(self, content: bytes) -> ExtractedDocument:
        try:
            reader = PdfReader(io.BytesIO(content))
            body_text = "\n\n".join(
                page.extract_text() or "" for page in reader.pages
            ).strip()
        except PdfReadError as exc:
            raise ExtractionException(f"Failed to parse PDF: {exc}") from exc

        title = None
        published_at = None

        metadata = reader.metadata
        if metadata is not None:
            title = metadata.title or None
            creation_date = metadata.creation_date
            if isinstance(creation_date, datetime):
                published_at = creation_date

        return ExtractedDocument(
            title=title, published_at=published_at, body_text=body_text
        )

    def _extract_html(self, content: bytes) -> ExtractedDocument:
        html = content.decode("utf-8", errors="replace")

        raw_result = trafilatura.extract(html, output_format="json", with_metadata=True)

        if raw_result is None:
            return ExtractedDocument(title=None, published_at=None, body_text="")

        result = json.loads(raw_result)

        title = result.get("title") or None
        body_text = result.get("text") or ""

        published_at = None
        date_str = result.get("date")
        if date_str:
            try:
                # trafilatura's own date field is date-only (no time or
                # zone) — UTC is an assumption, not a fact recovered
                # from the source, but a stated one is better than a
                # silently-naive datetime (ruff DTZ007) that could later
                # be compared against a real tz-aware value and raise.
                published_at = datetime.strptime(date_str, "%Y-%m-%d").replace(
                    tzinfo=UTC
                )
            except ValueError:
                # trafilatura's own date field isn't always strictly
                # YYYY-MM-DD in practice — best-effort only, same
                # reasoning `published_at` is `None`-tolerant everywhere
                # else in this pipeline.
                published_at = None

        return ExtractedDocument(
            title=title, published_at=published_at, body_text=body_text
        )
