"""In-memory fake implementing DocumentExtractor, for tests only.

Not a production adapter — same purpose `FakeObjectStorage`/
`FakeLLMClient` serve: no real trafilatura/pypdf parsing, deterministic,
returns whatever `ExtractedDocument` (or exception) the test configured.
"""

from __future__ import annotations

from domains.knowledge.src.ports.document_extractor import ExtractedDocument
from domains.knowledge.src.value_objects.document_format import DocumentFormat


class FakeDocumentExtractor:
    """Canned-response stand-in for the DocumentExtractor port.

    Two modes, chosen by which constructor argument is set — same shape
    `FakeLLMClient` already established: `result` returns a fixed
    `ExtractedDocument` on every call; `raises` raises that instead.
    Records every `(content, source_format)` call it received.
    """

    def __init__(
        self,
        *,
        result: ExtractedDocument | None = None,
        raises: Exception | None = None,
    ) -> None:
        self._result = result
        self._raises = raises
        self.calls: list[tuple[bytes, DocumentFormat]] = []

    def extract(
        self, content: bytes, source_format: DocumentFormat
    ) -> ExtractedDocument:
        self.calls.append((content, source_format))

        if self._raises is not None:
            raise self._raises

        if self._result is not None:
            return self._result

        return ExtractedDocument(title=None, published_at=None, body_text="")
