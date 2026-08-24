"""
DocumentFormat Value Object.

Represents the original file format a Document was uploaded as.
"""

from __future__ import annotations

from enum import StrEnum


class DocumentFormat(StrEnum):
    """Represents the format of the originally uploaded file.

    Exactly the three formats ADR-013 committed to for extraction —
    TEXT stored as-is, PDF via pypdf, HTML via trafilatura (see that
    ADR's Decision point 1). No DOCX/OCR-scanned-PDF yet; ADR-013's own
    Review section names "a file format beyond text/PDF/HTML" as a
    trigger to revisit, not something to speculatively add here now.

    Attributes:
        TEXT: Plain text file — no extraction step.
        PDF: PDF file — extracted via pypdf.
        HTML: HTML file — extracted via trafilatura.
    """

    TEXT = "TEXT"
    PDF = "PDF"
    HTML = "HTML"

    def __str__(self) -> str:
        """Return the format as a string."""
        return self.value
