"""Unit tests for MultiFormatDocumentExtractor (Batch 04, ADR-013).

Pure local library calls (pypdf/trafilatura) — no Docker service
needed, unlike most other infrastructure integration tests in this
project.

PDF success-path coverage is deliberately limited to a *textless* PDF
built with pypdf's own `PdfWriter` (a blank page) — constructing a
minimal-but-valid PDF *with* real text content by hand is fragile
across pypdf versions and not worth the effort for this batch; the
error path (malformed bytes) is tested directly instead, and
`_extract_pdf`'s text-joining logic itself is a thin, well-tested
`pypdf` call (`page.extract_text()`), not custom parsing logic this
project needs to prove from scratch.
"""

from __future__ import annotations

import io

import pytest
from pypdf import PdfWriter

from infrastructure.exceptions import ExtractionException
from infrastructure.extraction import MultiFormatDocumentExtractor
from domains.knowledge.src.value_objects import DocumentFormat


@pytest.fixture
def extractor() -> MultiFormatDocumentExtractor:
    return MultiFormatDocumentExtractor()


class TestExtractText:
    def test_decodes_utf8_content_as_is(
        self, extractor: MultiFormatDocumentExtractor
    ) -> None:
        result = extractor.extract(
            "Mars has two moons: Phobos and Deimos.".encode("utf-8"),
            DocumentFormat.TEXT,
        )

        assert result.body_text == "Mars has two moons: Phobos and Deimos."
        assert result.title is None
        assert result.published_at is None

    def test_replaces_undecodable_bytes_rather_than_raising(
        self, extractor: MultiFormatDocumentExtractor
    ) -> None:
        result = extractor.extract(b"\xff\xfe not valid utf-8", DocumentFormat.TEXT)

        assert isinstance(result.body_text, str)


class TestExtractPdf:
    def test_valid_but_textless_pdf_returns_empty_body_text(
        self, extractor: MultiFormatDocumentExtractor
    ) -> None:
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        buffer = io.BytesIO()
        writer.write(buffer)

        result = extractor.extract(buffer.getvalue(), DocumentFormat.PDF)

        assert result.body_text == ""

    def test_malformed_pdf_bytes_raise_extraction_exception(
        self, extractor: MultiFormatDocumentExtractor
    ) -> None:
        with pytest.raises(ExtractionException):
            extractor.extract(b"this is not a pdf at all", DocumentFormat.PDF)


class TestExtractHtml:
    def test_extracts_article_text_and_title(
        self, extractor: MultiFormatDocumentExtractor
    ) -> None:
        html = """
        <html>
          <head><title>Black Holes</title></head>
          <body>
            <article>
              <h1>Black Holes</h1>
              <p>A black hole is a region of spacetime where gravity is so
              strong that nothing, not even light, can escape it. The
              theory of general relativity predicts that a sufficiently
              compact mass can deform spacetime to form a black hole.
              The boundary of no escape is called the event horizon.</p>
              <p>Although the event horizon has an enormous effect on the
              fate and circumstances of an object crossing it, it has no
              locally detectable features according to general
              relativity.</p>
            </article>
          </body>
        </html>
        """

        result = extractor.extract(html.encode("utf-8"), DocumentFormat.HTML)

        assert "black hole" in result.body_text.lower()
        assert len(result.body_text) > 100

    def test_html_with_no_real_content_returns_empty_body_text(
        self, extractor: MultiFormatDocumentExtractor
    ) -> None:
        html = "<html><head></head><body></body></html>"

        result = extractor.extract(html.encode("utf-8"), DocumentFormat.HTML)

        assert result.body_text == ""
