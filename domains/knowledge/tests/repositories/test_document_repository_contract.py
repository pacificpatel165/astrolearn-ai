"""Contract tests for the DocumentRepository port.

Same convention test_fact_repository_contract.py established: written
against the port's contract, exercising InMemoryDocumentRepository — a
future real adapter's assertions should hold against these same tests.
"""

from __future__ import annotations

from datetime import timedelta

from domains.knowledge.src.aggregates import Document
from domains.knowledge.src.repositories import DocumentRepository
from domains.knowledge.src.value_objects import (
    DocumentFormat,
    DocumentId,
    DocumentStatus,
)

from .in_memory_document_repository import InMemoryDocumentRepository


def _make_document(source_format: DocumentFormat = DocumentFormat.HTML) -> Document:
    return Document.create(
        source_format=source_format,
        object_key="documents/test.html",
        original_filename="test.html",
    )


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_document_repository_protocol(
        self,
    ) -> None:
        repository = InMemoryDocumentRepository()

        assert isinstance(repository, DocumentRepository)


class TestSaveAndFindById:
    def test_save_then_find_by_id_returns_the_document(self) -> None:
        repository = InMemoryDocumentRepository()
        document = _make_document()

        repository.save(document)

        assert repository.find_by_id(document.id) == document

    def test_find_by_id_returns_none_when_not_found(self) -> None:
        repository = InMemoryDocumentRepository()

        assert repository.find_by_id(DocumentId.new()) is None

    def test_save_again_persists_a_status_transition(self) -> None:
        repository = InMemoryDocumentRepository()
        document = _make_document()
        repository.save(document)

        document.mark_processing()
        repository.save(document)

        reloaded = repository.find_by_id(document.id)
        assert reloaded is not None
        assert reloaded.status == document.status


class TestFindAll:
    def test_save_then_find_all_returns_the_document(self) -> None:
        repository = InMemoryDocumentRepository()
        document = _make_document()

        repository.save(document)

        assert repository.find_all() == [document]

    def test_find_all_returns_empty_list_when_nothing_saved(self) -> None:
        repository = InMemoryDocumentRepository()

        assert repository.find_all() == []

    def test_find_all_orders_oldest_created_at_first(self) -> None:
        repository = InMemoryDocumentRepository()

        newer = _make_document()
        older = Document(
            id=DocumentId.new(),
            source_format=DocumentFormat.HTML,
            object_key="documents/older.html",
            status=DocumentStatus.PENDING,
            created_at=newer.created_at - timedelta(days=1),
        )

        repository.save(newer)
        repository.save(older)

        results = repository.find_all()

        assert [document.id for document in results] == [older.id, newer.id]


class TestDelete:
    def test_delete_removes_the_document(self) -> None:
        repository = InMemoryDocumentRepository()
        document = _make_document()
        repository.save(document)

        repository.delete(document.id)

        assert repository.find_by_id(document.id) is None

    def test_delete_is_a_no_op_when_not_found(self) -> None:
        repository = InMemoryDocumentRepository()

        repository.delete(DocumentId.new())  # must not raise
