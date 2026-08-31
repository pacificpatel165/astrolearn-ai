"""Tests for chunk_text() and the end-to-end ProcessDocument use case."""

from __future__ import annotations

import pytest

from apps.knowledge.use_cases import ProcessDocument, ProcessDocumentRequest, chunk_text
from domains.ai_intelligence.tests.fakes.fake_embedding_client import (
    FakeEmbeddingClient,
)
from domains.ai_intelligence.tests.fakes.fake_vector_store import FakeVectorStore
from domains.knowledge.src.aggregates import Document
from domains.knowledge.src.exceptions import DocumentNotFoundError
from domains.knowledge.src.ports.document_extractor import ExtractedDocument
from domains.knowledge.src.value_objects import (
    DocumentFormat,
    DocumentId,
    DocumentStatus,
)
from domains.knowledge.tests.fakes.fake_document_extractor import FakeDocumentExtractor
from domains.knowledge.tests.fakes.fake_object_storage import FakeObjectStorage
from domains.knowledge.tests.repositories.in_memory_chunk_repository import (
    InMemoryChunkRepository,
)
from domains.knowledge.tests.repositories.in_memory_document_repository import (
    InMemoryDocumentRepository,
)
from infrastructure.exceptions import (
    EmbeddingException,
    ExtractionException,
    ObjectStorageException,
    VectorStoreException,
)


class TestChunkText:
    def test_empty_text_returns_no_chunks(self) -> None:
        assert chunk_text("") == []
        assert chunk_text("   ") == []

    def test_short_text_returns_one_chunk(self) -> None:
        chunks = chunk_text("Mars has two moons: Phobos and Deimos.")

        assert len(chunks) == 1
        assert chunks[0] == "Mars has two moons: Phobos and Deimos."

    def test_long_text_splits_into_multiple_overlapping_chunks(self) -> None:
        # ~1500 words, well over one 500-token window.
        long_text = " ".join(["word"] * 1500)

        chunks = chunk_text(long_text, chunk_size_tokens=500, overlap_tokens=75)

        assert len(chunks) > 1

    def test_chunks_together_cover_the_full_text(self) -> None:
        long_text = " ".join(f"word{i}" for i in range(1500))

        chunks = chunk_text(long_text, chunk_size_tokens=500, overlap_tokens=75)

        # The first and last words must appear somewhere across the
        # chunk set — a coarse but real "nothing got dropped" check.
        assert "word0" in chunks[0]
        assert "word1499" in chunks[-1]


def _make_pending_document(
    source_format: DocumentFormat = DocumentFormat.HTML,
) -> Document:
    return Document.create(
        source_format=source_format,
        object_key="documents/test.html",
        original_filename="test.html",
    )


@pytest.fixture
def document_repository() -> InMemoryDocumentRepository:
    return InMemoryDocumentRepository()


@pytest.fixture
def chunk_repository() -> InMemoryChunkRepository:
    return InMemoryChunkRepository()


@pytest.fixture
def object_storage() -> FakeObjectStorage:
    storage = FakeObjectStorage()
    storage.objects["documents/test.html"] = b"<html>content</html>"
    storage.content_types["documents/test.html"] = "text/html"
    return storage


@pytest.fixture
def embedding_client() -> FakeEmbeddingClient:
    return FakeEmbeddingClient()


@pytest.fixture
def vector_store() -> FakeVectorStore:
    return FakeVectorStore()


def _build_use_case(
    document_repository: InMemoryDocumentRepository,
    chunk_repository: InMemoryChunkRepository,
    object_storage: FakeObjectStorage,
    document_extractor: FakeDocumentExtractor,
    embedding_client: FakeEmbeddingClient | None = None,
    vector_store: FakeVectorStore | None = None,
) -> ProcessDocument:
    return ProcessDocument(
        document_repository=document_repository,
        chunk_repository=chunk_repository,
        object_storage=object_storage,
        document_extractor=document_extractor,
        embedding_client=embedding_client or FakeEmbeddingClient(),
        vector_store=vector_store or FakeVectorStore(),
    )


class TestProcessDocumentSuccess:
    def test_transitions_pending_document_to_ready(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)
        extractor = FakeDocumentExtractor(
            result=ExtractedDocument(
                title="Black Holes",
                published_at=None,
                body_text="Mars has two moons: Phobos and Deimos.",
            )
        )
        use_case = _build_use_case(
            document_repository, chunk_repository, object_storage, extractor
        )

        result = use_case.execute(ProcessDocumentRequest(document_id=document.id))

        assert result.document.status == DocumentStatus.READY
        assert result.document.title == "Black Holes"

    def test_persists_chunks(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)
        extractor = FakeDocumentExtractor(
            result=ExtractedDocument(
                title=None, published_at=None, body_text="Some real body text."
            )
        )
        use_case = _build_use_case(
            document_repository, chunk_repository, object_storage, extractor
        )

        result = use_case.execute(ProcessDocumentRequest(document_id=document.id))

        assert len(result.chunks) == 1
        assert chunk_repository.find_by_document_id(document.id) == result.chunks

    def test_indexes_every_chunk_as_source_type_chunk_with_no_topic(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)
        extractor = FakeDocumentExtractor(
            result=ExtractedDocument(
                title=None, published_at=None, body_text="Some real body text."
            )
        )
        vector_store = FakeVectorStore()
        use_case = _build_use_case(
            document_repository,
            chunk_repository,
            object_storage,
            extractor,
            vector_store=vector_store,
        )

        result = use_case.execute(ProcessDocumentRequest(document_id=document.id))

        assert len(vector_store.upserted) == 1
        upserted = vector_store.upserted[0]
        assert upserted.source_type == "chunk"
        assert upserted.source_id == str(result.chunks[0].id)
        assert upserted.topic is None

    def test_ensures_the_collection_before_indexing(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)
        extractor = FakeDocumentExtractor(
            result=ExtractedDocument(title=None, published_at=None, body_text="text")
        )
        vector_store = FakeVectorStore()
        use_case = _build_use_case(
            document_repository,
            chunk_repository,
            object_storage,
            extractor,
            vector_store=vector_store,
        )

        use_case.execute(ProcessDocumentRequest(document_id=document.id))

        assert vector_store.ensure_collection_called is True

    def test_saves_the_document_as_processing_before_extraction(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)
        extractor = FakeDocumentExtractor(
            result=ExtractedDocument(title=None, published_at=None, body_text="text")
        )
        use_case = _build_use_case(
            document_repository, chunk_repository, object_storage, extractor
        )

        use_case.execute(ProcessDocumentRequest(document_id=document.id))

        # By the time execute() returns the document is READY, but the
        # PROCESSING save must have happened first — verified indirectly
        # via the extractor having actually been called with the right
        # bytes (proves mark_processing()+save() didn't block extraction).
        assert extractor.calls == [(b"<html>content</html>", DocumentFormat.HTML)]

    def test_raises_when_document_does_not_exist(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        extractor = FakeDocumentExtractor()
        use_case = _build_use_case(
            document_repository, chunk_repository, object_storage, extractor
        )

        with pytest.raises(DocumentNotFoundError):
            use_case.execute(ProcessDocumentRequest(document_id=DocumentId.new()))


class TestProcessDocumentFailure:
    def test_marks_failed_on_empty_extracted_text(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)
        extractor = FakeDocumentExtractor(
            result=ExtractedDocument(title=None, published_at=None, body_text="   ")
        )
        use_case = _build_use_case(
            document_repository, chunk_repository, object_storage, extractor
        )

        result = use_case.execute(ProcessDocumentRequest(document_id=document.id))

        assert result.document.status == DocumentStatus.FAILED
        assert result.document.error_message is not None
        assert result.chunks == []

    def test_marks_failed_on_extraction_exception(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)
        extractor = FakeDocumentExtractor(raises=ExtractionException("bad PDF"))
        use_case = _build_use_case(
            document_repository, chunk_repository, object_storage, extractor
        )

        result = use_case.execute(ProcessDocumentRequest(document_id=document.id))

        assert result.document.status == DocumentStatus.FAILED
        assert result.document.error_message == "bad PDF"

    def test_marks_failed_on_embedding_exception(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)
        extractor = FakeDocumentExtractor(
            result=ExtractedDocument(title=None, published_at=None, body_text="text")
        )
        embedding_client = FakeEmbeddingClient(
            raises=EmbeddingException("model failed to load")
        )
        use_case = _build_use_case(
            document_repository,
            chunk_repository,
            object_storage,
            extractor,
            embedding_client=embedding_client,
        )

        result = use_case.execute(ProcessDocumentRequest(document_id=document.id))

        assert result.document.status == DocumentStatus.FAILED
        assert result.document.error_message == "model failed to load"

    def test_marks_failed_on_vector_store_exception(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)
        extractor = FakeDocumentExtractor(
            result=ExtractedDocument(title=None, published_at=None, body_text="text")
        )
        vector_store = FakeVectorStore(
            raises=VectorStoreException("Qdrant unreachable")
        )
        use_case = _build_use_case(
            document_repository,
            chunk_repository,
            object_storage,
            extractor,
            vector_store=vector_store,
        )

        result = use_case.execute(ProcessDocumentRequest(document_id=document.id))

        assert result.document.status == DocumentStatus.FAILED
        assert result.document.error_message == "Qdrant unreachable"

    def test_chunks_already_saved_stay_persisted_even_if_indexing_fails(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)
        extractor = FakeDocumentExtractor(
            result=ExtractedDocument(title=None, published_at=None, body_text="text")
        )
        embedding_client = FakeEmbeddingClient(raises=EmbeddingException("boom"))
        use_case = _build_use_case(
            document_repository,
            chunk_repository,
            object_storage,
            extractor,
            embedding_client=embedding_client,
        )

        use_case.execute(ProcessDocumentRequest(document_id=document.id))

        # Confirms the design decision (Batch-05, AskUserQuestion): a
        # chunk-3-of-5 indexing failure doesn't roll back the chunks
        # already saved to Postgres — only the Document's own status
        # reflects the overall failure.
        assert len(chunk_repository.find_by_document_id(document.id)) == 1

    def test_marks_failed_when_object_storage_unreachable(
        self, document_repository, chunk_repository
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)

        class _RaisingObjectStorage:
            def put_object(self, key, data, content_type) -> None:
                raise NotImplementedError

            def get_object(self, key: str) -> bytes:
                raise ObjectStorageException("MinIO unreachable")

            def delete_object(self, key: str) -> None:
                # Batch 10b added `delete_object` to the `ObjectStorage`
                # protocol; this fake only needs to satisfy the protocol
                # shape for mypy — nothing in this test calls delete.
                raise NotImplementedError

        extractor = FakeDocumentExtractor()
        use_case = ProcessDocument(
            document_repository=document_repository,
            chunk_repository=chunk_repository,
            object_storage=_RaisingObjectStorage(),
            document_extractor=extractor,
            embedding_client=FakeEmbeddingClient(),
            vector_store=FakeVectorStore(),
        )

        result = use_case.execute(ProcessDocumentRequest(document_id=document.id))

        assert result.document.status == DocumentStatus.FAILED
        assert result.document.error_message == "MinIO unreachable"

    def test_does_not_persist_chunks_on_failure(
        self, document_repository, chunk_repository, object_storage
    ) -> None:
        document = _make_pending_document()
        document_repository.save(document)
        extractor = FakeDocumentExtractor(raises=ExtractionException("bad PDF"))
        use_case = _build_use_case(
            document_repository, chunk_repository, object_storage, extractor
        )

        use_case.execute(ProcessDocumentRequest(document_id=document.id))

        assert chunk_repository.find_by_document_id(document.id) == []
