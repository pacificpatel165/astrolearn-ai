"""End-to-end tests for the DeleteDocument use case (Batch 10b)."""

from __future__ import annotations

import pytest

from apps.knowledge.use_cases import DeleteDocument, DeleteDocumentRequest
from domains.ai_intelligence.tests.fakes.fake_vector_store import FakeVectorStore
from domains.knowledge.src.aggregates import Chunk, Document
from domains.knowledge.src.exceptions import DocumentNotFoundError
from domains.knowledge.src.value_objects import ChunkContent, DocumentFormat, DocumentId
from domains.knowledge.tests.fakes.fake_object_storage import FakeObjectStorage
from domains.knowledge.tests.repositories.in_memory_chunk_repository import (
    InMemoryChunkRepository,
)
from domains.knowledge.tests.repositories.in_memory_document_repository import (
    InMemoryDocumentRepository,
)


@pytest.fixture
def document_repository() -> InMemoryDocumentRepository:
    return InMemoryDocumentRepository()


@pytest.fixture
def chunk_repository() -> InMemoryChunkRepository:
    return InMemoryChunkRepository()


@pytest.fixture
def object_storage() -> FakeObjectStorage:
    return FakeObjectStorage()


@pytest.fixture
def vector_store() -> FakeVectorStore:
    return FakeVectorStore()


@pytest.fixture
def delete_document(
    document_repository: InMemoryDocumentRepository,
    chunk_repository: InMemoryChunkRepository,
    object_storage: FakeObjectStorage,
    vector_store: FakeVectorStore,
) -> DeleteDocument:
    return DeleteDocument(
        document_repository=document_repository,
        chunk_repository=chunk_repository,
        object_storage=object_storage,
        vector_store=vector_store,
    )


def _save_document_with_chunks(
    *,
    document_repository: InMemoryDocumentRepository,
    chunk_repository: InMemoryChunkRepository,
    object_storage: FakeObjectStorage,
    chunk_count: int = 2,
) -> Document:
    document = Document.create(
        source_format=DocumentFormat.HTML,
        object_key="documents/test.html",
        original_filename="test.html",
    )
    document_repository.save(document)
    object_storage.put_object(
        document.object_key, b"<html>content</html>", content_type="text/html"
    )

    chunks = [
        Chunk.create(
            document_id=document.id,
            sequence_number=index,
            content=ChunkContent.from_string(f"chunk {index}"),
        )
        for index in range(chunk_count)
    ]
    chunk_repository.save_many(chunks)

    return document


class TestDeleteDocument:
    def test_removes_the_document_row(
        self,
        delete_document: DeleteDocument,
        document_repository: InMemoryDocumentRepository,
        chunk_repository: InMemoryChunkRepository,
        object_storage: FakeObjectStorage,
    ) -> None:
        document = _save_document_with_chunks(
            document_repository=document_repository,
            chunk_repository=chunk_repository,
            object_storage=object_storage,
        )

        delete_document.execute(DeleteDocumentRequest(document_id=str(document.id)))

        assert document_repository.find_by_id(document.id) is None

    def test_removes_every_chunk(
        self,
        delete_document: DeleteDocument,
        document_repository: InMemoryDocumentRepository,
        chunk_repository: InMemoryChunkRepository,
        object_storage: FakeObjectStorage,
    ) -> None:
        document = _save_document_with_chunks(
            document_repository=document_repository,
            chunk_repository=chunk_repository,
            object_storage=object_storage,
        )

        delete_document.execute(DeleteDocumentRequest(document_id=str(document.id)))

        assert chunk_repository.find_by_document_id(document.id) == []

    def test_removes_the_raw_file(
        self,
        delete_document: DeleteDocument,
        document_repository: InMemoryDocumentRepository,
        chunk_repository: InMemoryChunkRepository,
        object_storage: FakeObjectStorage,
    ) -> None:
        document = _save_document_with_chunks(
            document_repository=document_repository,
            chunk_repository=chunk_repository,
            object_storage=object_storage,
        )

        delete_document.execute(DeleteDocumentRequest(document_id=str(document.id)))

        assert document.object_key in object_storage.deleted_keys
        assert document.object_key not in object_storage.objects

    def test_removes_every_chunks_indexed_vector(
        self,
        delete_document: DeleteDocument,
        document_repository: InMemoryDocumentRepository,
        chunk_repository: InMemoryChunkRepository,
        object_storage: FakeObjectStorage,
        vector_store: FakeVectorStore,
    ) -> None:
        document = _save_document_with_chunks(
            document_repository=document_repository,
            chunk_repository=chunk_repository,
            object_storage=object_storage,
            chunk_count=2,
        )
        chunk_ids = {
            str(chunk.id) for chunk in chunk_repository.find_by_document_id(document.id)
        }

        delete_document.execute(DeleteDocumentRequest(document_id=str(document.id)))

        assert set(vector_store.deleted_source_ids) == chunk_ids

    def test_does_not_call_vector_store_when_there_are_no_chunks(
        self,
        delete_document: DeleteDocument,
        document_repository: InMemoryDocumentRepository,
        vector_store: FakeVectorStore,
    ) -> None:
        document = Document.create(
            source_format=DocumentFormat.HTML,
            object_key="documents/empty.html",
            original_filename="empty.html",
        )
        document_repository.save(document)

        delete_document.execute(DeleteDocumentRequest(document_id=str(document.id)))

        assert vector_store.deleted_source_ids == []

    def test_raises_when_document_does_not_exist(
        self, delete_document: DeleteDocument
    ) -> None:
        with pytest.raises(DocumentNotFoundError):
            delete_document.execute(
                DeleteDocumentRequest(document_id=str(DocumentId.new()))
            )
