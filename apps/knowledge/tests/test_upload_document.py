"""End-to-end test for the UploadDocument use case."""

from __future__ import annotations

import pytest

from apps.knowledge.use_cases import UploadDocument, UploadDocumentRequest
from domains.knowledge.src.events import DocumentUploaded
from domains.knowledge.src.exceptions import UnsupportedDocumentFormatError
from domains.knowledge.src.value_objects import DocumentFormat, DocumentStatus
from domains.knowledge.tests.fakes.fake_document_processing_queue import (
    FakeDocumentProcessingQueue,
)
from domains.knowledge.tests.fakes.fake_object_storage import FakeObjectStorage
from domains.knowledge.tests.repositories.in_memory_document_repository import (
    InMemoryDocumentRepository,
)


@pytest.fixture
def object_storage() -> FakeObjectStorage:
    return FakeObjectStorage()


@pytest.fixture
def document_repository() -> InMemoryDocumentRepository:
    return InMemoryDocumentRepository()


@pytest.fixture
def processing_queue() -> FakeDocumentProcessingQueue:
    return FakeDocumentProcessingQueue()


@pytest.fixture
def upload_document(
    object_storage: FakeObjectStorage,
    document_repository: InMemoryDocumentRepository,
    processing_queue: FakeDocumentProcessingQueue,
) -> UploadDocument:
    return UploadDocument(
        object_storage=object_storage,
        document_repository=document_repository,
        processing_queue=processing_queue,
    )


class TestUploadDocument:
    def test_creates_a_document_pending(self, upload_document) -> None:
        result = upload_document.execute(
            UploadDocumentRequest(filename="black-holes.html", content=b"<html></html>")
        )

        assert result.document.source_format == DocumentFormat.HTML
        assert result.document.status == DocumentStatus.PENDING

    def test_records_the_original_filename(self, upload_document) -> None:
        result = upload_document.execute(
            UploadDocumentRequest(filename="mars-notes.txt", content=b"content")
        )

        assert result.document.original_filename == "mars-notes.txt"

    def test_stores_the_raw_file_in_object_storage(
        self, upload_document, object_storage: FakeObjectStorage
    ) -> None:
        result = upload_document.execute(
            UploadDocumentRequest(filename="notes.txt", content=b"Mars has two moons.")
        )

        stored_key = result.document.object_key
        assert object_storage.objects[stored_key] == b"Mars has two moons."
        assert object_storage.content_types[stored_key] == "text/plain"

    def test_object_key_contains_the_document_id(self, upload_document) -> None:
        result = upload_document.execute(
            UploadDocumentRequest(filename="report.pdf", content=b"%PDF-1.4")
        )

        assert str(result.document.id) in result.document.object_key

    def test_persists_the_document(
        self, upload_document, document_repository: InMemoryDocumentRepository
    ) -> None:
        result = upload_document.execute(
            UploadDocumentRequest(filename="notes.txt", content=b"content")
        )

        assert document_repository.find_by_id(result.document.id) == result.document

    def test_enqueues_processing(
        self, upload_document, processing_queue: FakeDocumentProcessingQueue
    ) -> None:
        result = upload_document.execute(
            UploadDocumentRequest(filename="notes.txt", content=b"content")
        )

        assert processing_queue.enqueued == [result.document.id]

    def test_returns_document_uploaded_event(self, upload_document) -> None:
        result = upload_document.execute(
            UploadDocumentRequest(filename="notes.txt", content=b"content")
        )

        assert len(result.events) == 1
        assert isinstance(result.events[0], DocumentUploaded)
        assert result.events[0].document_id == result.document.id

    def test_resolves_format_from_extension_case_insensitively(
        self, upload_document
    ) -> None:
        result = upload_document.execute(
            UploadDocumentRequest(filename="report.PDF", content=b"%PDF-1.4")
        )

        assert result.document.source_format == DocumentFormat.PDF

    def test_htm_extension_maps_to_html(self, upload_document) -> None:
        result = upload_document.execute(
            UploadDocumentRequest(filename="page.htm", content=b"<html></html>")
        )

        assert result.document.source_format == DocumentFormat.HTML

    def test_raises_on_unsupported_extension(self, upload_document) -> None:
        with pytest.raises(UnsupportedDocumentFormatError):
            upload_document.execute(
                UploadDocumentRequest(filename="report.docx", content=b"content")
            )

    def test_raises_on_missing_extension(self, upload_document) -> None:
        with pytest.raises(UnsupportedDocumentFormatError):
            upload_document.execute(
                UploadDocumentRequest(filename="README", content=b"content")
            )

    def test_does_not_store_or_enqueue_when_format_is_unsupported(
        self,
        upload_document,
        object_storage: FakeObjectStorage,
        processing_queue: FakeDocumentProcessingQueue,
    ) -> None:
        with pytest.raises(UnsupportedDocumentFormatError):
            upload_document.execute(
                UploadDocumentRequest(filename="report.docx", content=b"content")
            )

        assert object_storage.objects == {}
        assert processing_queue.enqueued == []
