"""Tests for Document.create() and its status state machine."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from domains.knowledge.src.aggregates import Document
from domains.knowledge.src.events import (
    DocumentProcessingFailed,
    DocumentProcessingStarted,
    DocumentReady,
    DocumentUploaded,
)
from domains.knowledge.src.exceptions import InvalidDocumentStatusTransitionError
from domains.knowledge.src.value_objects import (
    DocumentFormat,
    DocumentId,
    DocumentStatus,
)


def _make_document(source_format: DocumentFormat = DocumentFormat.HTML) -> Document:
    return Document.create(
        source_format=source_format,
        object_key="documents/test.html",
        original_filename="test.html",
    )


class TestDocumentCreate:
    def test_assigns_a_new_id(self) -> None:
        first = _make_document()
        second = _make_document()

        assert first.id != second.id

    def test_starts_pending(self) -> None:
        document = _make_document()

        assert document.status == DocumentStatus.PENDING

    def test_stores_source_format_and_object_key(self) -> None:
        document = _make_document(DocumentFormat.PDF)

        assert document.source_format == DocumentFormat.PDF
        assert document.object_key == "documents/test.html"

    def test_title_published_at_and_error_message_start_none(self) -> None:
        document = _make_document()

        assert document.title is None
        assert document.published_at is None
        assert document.error_message is None

    def test_stores_original_filename(self) -> None:
        document = _make_document()

        assert document.original_filename == "test.html"

    def test_reconstructed_document_defaults_original_filename_to_none(self) -> None:
        """A Document reconstructed via the plain constructor (e.g. a row
        persisted before this field existed) has no real value to
        reconstruct here — None, not a fake placeholder, is correct.
        """
        document = Document(
            id=DocumentId.new(),
            source_format=DocumentFormat.HTML,
            object_key="documents/legacy.html",
            status=DocumentStatus.READY,
            created_at=datetime.now(UTC),
        )

        assert document.original_filename is None

    def test_sets_created_at(self) -> None:
        document = _make_document()

        assert document.created_at is not None

    def test_records_document_uploaded_event(self) -> None:
        document = _make_document(DocumentFormat.TEXT)

        events = document.pull_domain_events()

        assert len(events) == 1
        assert isinstance(events[0], DocumentUploaded)
        assert events[0].document_id == document.id
        assert events[0].source_format == DocumentFormat.TEXT

    def test_pull_domain_events_drains_the_list(self) -> None:
        document = _make_document()

        document.pull_domain_events()

        assert document.pull_domain_events() == []

    def test_two_documents_with_the_same_object_key_are_not_equal(self) -> None:
        first = _make_document()
        second = _make_document()

        assert first != second

    def test_accepts_a_pre_generated_id(self) -> None:
        """Batch 03: the upload use case needs the id before the Document
        exists, to name the MinIO object key it's stored under."""
        pre_generated_id = DocumentId.new()

        document = Document.create(
            id=pre_generated_id,
            source_format=DocumentFormat.HTML,
            object_key="documents/test.html",
            original_filename="test.html",
        )

        assert document.id == pre_generated_id

    def test_omitting_id_still_generates_a_fresh_one(self) -> None:
        first = _make_document()
        second = _make_document()

        assert first.id != second.id


class TestMarkProcessing:
    def test_moves_pending_to_processing(self) -> None:
        document = _make_document()

        document.mark_processing()

        assert document.status == DocumentStatus.PROCESSING

    def test_records_document_processing_started_event(self) -> None:
        document = _make_document()
        document.pull_domain_events()

        document.mark_processing()

        events = document.pull_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], DocumentProcessingStarted)
        assert events[0].document_id == document.id

    def test_raises_when_already_processing(self) -> None:
        document = _make_document()
        document.mark_processing()

        with pytest.raises(InvalidDocumentStatusTransitionError):
            document.mark_processing()

    def test_raises_when_already_ready(self) -> None:
        document = _make_document()
        document.mark_processing()
        document.mark_ready(title="Black Holes", published_at=None)

        with pytest.raises(InvalidDocumentStatusTransitionError):
            document.mark_processing()

    def test_raises_when_already_failed(self) -> None:
        document = _make_document()
        document.mark_failed(error_message="extraction failed")

        with pytest.raises(InvalidDocumentStatusTransitionError):
            document.mark_processing()


class TestMarkReady:
    def test_moves_processing_to_ready(self) -> None:
        document = _make_document()
        document.mark_processing()

        document.mark_ready(
            title="Black Holes", published_at=datetime(2024, 1, 1, tzinfo=UTC)
        )

        assert document.status == DocumentStatus.READY
        assert document.title == "Black Holes"
        assert document.published_at == datetime(2024, 1, 1, tzinfo=UTC)

    def test_allows_none_title_and_published_at(self) -> None:
        document = _make_document()
        document.mark_processing()

        document.mark_ready(title=None, published_at=None)

        assert document.status == DocumentStatus.READY
        assert document.title is None
        assert document.published_at is None

    def test_records_document_ready_event(self) -> None:
        document = _make_document()
        document.mark_processing()
        document.pull_domain_events()

        document.mark_ready(title="Black Holes", published_at=None)

        events = document.pull_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], DocumentReady)
        assert events[0].document_id == document.id

    def test_raises_when_still_pending(self) -> None:
        document = _make_document()

        with pytest.raises(InvalidDocumentStatusTransitionError):
            document.mark_ready(title="Black Holes", published_at=None)

    def test_raises_when_already_ready(self) -> None:
        document = _make_document()
        document.mark_processing()
        document.mark_ready(title="Black Holes", published_at=None)

        with pytest.raises(InvalidDocumentStatusTransitionError):
            document.mark_ready(title="Black Holes", published_at=None)

    def test_raises_when_failed(self) -> None:
        document = _make_document()
        document.mark_failed(error_message="extraction failed")

        with pytest.raises(InvalidDocumentStatusTransitionError):
            document.mark_ready(title="Black Holes", published_at=None)


class TestMarkFailed:
    def test_moves_pending_to_failed(self) -> None:
        document = _make_document()

        document.mark_failed(error_message="unreadable file")

        assert document.status == DocumentStatus.FAILED
        assert document.error_message == "unreadable file"

    def test_moves_processing_to_failed(self) -> None:
        document = _make_document()
        document.mark_processing()

        document.mark_failed(error_message="trafilatura returned no content")

        assert document.status == DocumentStatus.FAILED
        assert document.error_message == "trafilatura returned no content"

    def test_records_document_processing_failed_event(self) -> None:
        document = _make_document()
        document.pull_domain_events()

        document.mark_failed(error_message="unreadable file")

        events = document.pull_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], DocumentProcessingFailed)
        assert events[0].document_id == document.id
        assert events[0].error_message == "unreadable file"

    def test_raises_when_already_ready(self) -> None:
        document = _make_document()
        document.mark_processing()
        document.mark_ready(title="Black Holes", published_at=None)

        with pytest.raises(InvalidDocumentStatusTransitionError):
            document.mark_failed(error_message="too late")

    def test_raises_when_already_failed(self) -> None:
        document = _make_document()
        document.mark_failed(error_message="first failure")

        with pytest.raises(InvalidDocumentStatusTransitionError):
            document.mark_failed(error_message="second failure")
