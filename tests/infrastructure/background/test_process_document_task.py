"""Integration test for the real ProcessDocument Celery task (Batch 04,
ADR-013; Batch 05 extends it to embed+index) — end to end against real
Postgres, real MinIO, and real Qdrant.

Skip-if-unreachable, same pattern every other Docker-backed integration
test in this project follows, extended to cover every service this one
touches. Runs the task via `.apply()` — Celery's synchronous, in-process
call, which needs no running worker or broker connection, only the task
body itself (and therefore Postgres/MinIO/Qdrant) to be real.

Batch 05 note: this also exercises a real `sentence-transformers`
model load (`all-MiniLM-L6-v2`) — downloaded from HuggingFace on first
run if not already cached, a real network dependency this test accepts
the same way it already accepts real Postgres/MinIO/Qdrant, none of
which are mocked here.

`initialize_persistence()` is called directly in this test's own
fixture, not via the app or a worker process — `.apply()` runs the task
function directly in this test process, which never goes through
`apps/api/main.py`'s startup or `celery_app.py`'s `worker_process_init`
signal (that only fires inside a real `celery worker` process).
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError

from domains.knowledge.src.aggregates import Document
from domains.knowledge.src.value_objects import DocumentFormat, DocumentStatus
from infrastructure.background.process_document_task import process_document_task
from infrastructure.config import get_settings
from infrastructure.exceptions import ObjectStorageException, VectorStoreException
from infrastructure.object_storage import MinioObjectStorageClient
from infrastructure.persistence import (
    Base,
    ChunkModel,
    DocumentModel,
    SqlAlchemyDocumentRepository,
    initialize_persistence,
)
from infrastructure.vector_store import QdrantVectorStoreClient


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    settings = get_settings()
    database_url = settings.persistence.database_url

    try:
        probe = create_engine(database_url, future=True)
        with probe.connect():
            pass
        probe.dispose()
    except OperationalError:
        pytest.skip(
            "Postgres is not reachable at the PERSISTENCE__* settings "
            "configured in .env — skipping ProcessDocument task "
            "integration tests."
        )

    try:
        MinioObjectStorageClient(
            endpoint=settings.object_storage.endpoint,
            access_key=settings.object_storage.access_key,
            secret_key=settings.object_storage.secret_key,
            bucket=settings.object_storage.bucket,
        ).ensure_bucket_exists()
    except ObjectStorageException:
        pytest.skip(
            "MinIO is not reachable at the OBJECT_STORAGE__* settings "
            "configured in .env — skipping ProcessDocument task "
            "integration tests."
        )

    try:
        QdrantVectorStoreClient(
            host=settings.vector_store.host,
            port=settings.vector_store.port,
            collection_name=settings.vector_store.collection_name,
            vector_size=settings.vector_store.vector_size,
        ).list_collections()
    except VectorStoreException:
        pytest.skip(
            "Qdrant is not reachable at the VECTOR_STORE__* settings "
            "configured in .env — skipping ProcessDocument task "
            "integration tests."
        )

    db_engine = create_engine(database_url, future=True)
    Base.metadata.create_all(db_engine)
    initialize_persistence()

    yield db_engine

    db_engine.dispose()


@pytest.fixture
def document(engine: Engine) -> Iterator[Document]:
    settings = get_settings().object_storage
    object_storage = MinioObjectStorageClient(
        endpoint=settings.endpoint,
        access_key=settings.access_key,
        secret_key=settings.secret_key,
        bucket=settings.bucket,
    )

    from infrastructure.persistence import get_session

    session = get_session()

    new_document = Document.create(
        source_format=DocumentFormat.TEXT,
        object_key="documents/process-document-task-test.txt",
        original_filename="process-document-task-test.txt",
    )
    object_storage.put_object(
        new_document.object_key,
        b"Mars has two moons: Phobos and Deimos.",
        content_type="text/plain",
    )
    SqlAlchemyDocumentRepository(session).save(new_document)
    session.close()

    yield new_document

    cleanup_session = get_session()
    cleanup_session.query(ChunkModel).delete()
    cleanup_session.query(DocumentModel).delete()
    cleanup_session.commit()
    cleanup_session.close()


class TestProcessDocumentTask:
    def test_processes_a_pending_document_to_ready(self, document: Document) -> None:
        from infrastructure.persistence import get_session

        process_document_task.apply(args=[str(document.id)])

        session = get_session()
        found = SqlAlchemyDocumentRepository(session).find_by_id(document.id)
        session.close()

        assert found is not None
        assert found.status == DocumentStatus.READY
