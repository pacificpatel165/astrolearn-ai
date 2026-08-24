"""UnsupportedDocumentFormatError."""

from __future__ import annotations

from .knowledge_exceptions import KnowledgeDomainError


class UnsupportedDocumentFormatError(KnowledgeDomainError):
    """Raised when an uploaded file's extension doesn't map to one of
    ADR-013's three supported formats (TEXT/PDF/HTML) — see
    `UploadDocument`'s own docstring for the extension mapping.
    """
