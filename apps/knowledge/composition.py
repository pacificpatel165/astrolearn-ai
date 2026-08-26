"""Composition Root for apps/knowledge — wires real adapters together.

Deliberately not built in Batch-01, for the exact reason
`apps/identity/composition.py`'s own docstring gives: a composition
root's entire job is binding *real* adapters to the domain's ports, and
there was nothing real to bind yet — only `InMemoryFactRepository`, a
test fake. Now that `SqlAlchemyFactRepository` (Batch-02) exists, this
is the one file allowed to import concrete infrastructure classes on
behalf of Knowledge's application layer. `AddFact`/`ListFacts`
themselves only ever depend on `FactRepository`, never on
`infrastructure/` directly.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

# Batch 05: embedding/vector-search wiring is AI Intelligence's
# responsibility (ADR-010), not Knowledge's — reusing its builders here
# (rather than constructing `SentenceTransformersEmbeddingClient`/
# `QdrantVectorStoreClient` a second time) keeps model/collection
# details out of this composition root entirely. Same cross-app
# composition-root dependency `apps/assessment/composition.py` already
# has on this module's own builders, just in the other direction.
from apps.ai_intelligence.composition import (
    build_embedding_client,
    build_vector_store,
)
from infrastructure.background import (
    CeleryDocumentProcessingQueue,
    CeleryFactIndexingQueue,
)
from infrastructure.config import get_settings
from infrastructure.extraction import MultiFormatDocumentExtractor
from infrastructure.object_storage import MinioObjectStorageClient
from infrastructure.persistence import (
    SqlAlchemyChunkRepository,
    SqlAlchemyDocumentRepository,
    SqlAlchemyFactRepository,
)

from .use_cases import (
    AddFact,
    DeleteDocument,
    ImportFacts,
    ListDocuments,
    ListFacts,
    ListFactsByTopic,
    ListTopics,
    ProcessDocument,
    UploadDocument,
)


def build_add_fact(session: Session) -> AddFact:
    """Wire a fully real AddFact use case for one unit of work.

    A `Session` is passed in rather than created here — same
    one-Session-per-call contract every `build_*` function in
    `apps/identity/composition.py` follows.
    """
    repository = SqlAlchemyFactRepository(session)
    indexing_queue = CeleryFactIndexingQueue()

    return AddFact(repository=repository, indexing_queue=indexing_queue)


def build_import_facts(session: Session) -> ImportFacts:
    """Wire a fully real ImportFacts use case for one unit of work.

    Batch-07.
    """
    repository = SqlAlchemyFactRepository(session)
    indexing_queue = CeleryFactIndexingQueue()

    return ImportFacts(repository=repository, indexing_queue=indexing_queue)


def build_list_facts(session: Session) -> ListFacts:
    """Wire a fully real ListFacts use case for one unit of work."""
    repository = SqlAlchemyFactRepository(session)

    return ListFacts(repository=repository)


def build_list_facts_by_topic(session: Session) -> ListFactsByTopic:
    """Wire a fully real ListFactsByTopic use case for one unit of work.

    Batch-04.
    """
    repository = SqlAlchemyFactRepository(session)

    return ListFactsByTopic(repository=repository)


def build_list_topics(session: Session) -> ListTopics:
    """Wire a fully real ListTopics use case for one unit of work.

    Batch-04.
    """
    repository = SqlAlchemyFactRepository(session)

    return ListTopics(repository=repository)


def build_upload_document(session: Session) -> UploadDocument:
    """Wire a fully real UploadDocument use case for one unit of work.

    Batch-03 (ADR-013). `MinioObjectStorageClient` and
    `CeleryDocumentProcessingQueue` are built fresh per call, same as
    `SqlAlchemyDocumentRepository` — cheap to construct, no state worth
    reusing across requests (mirrors `apps/api/dependencies.py`'s own
    `get_token_service` reasoning for why that's fine here too).
    """
    document_repository = SqlAlchemyDocumentRepository(session)

    settings = get_settings().object_storage
    object_storage = MinioObjectStorageClient(
        endpoint=settings.endpoint,
        access_key=settings.access_key,
        secret_key=settings.secret_key,
        bucket=settings.bucket,
    )
    object_storage.ensure_bucket_exists()

    processing_queue = CeleryDocumentProcessingQueue()

    return UploadDocument(
        object_storage=object_storage,
        document_repository=document_repository,
        processing_queue=processing_queue,
    )


def build_list_documents(session: Session) -> ListDocuments:
    """Wire a fully real ListDocuments use case for one unit of work.

    Batch 10 — the Admin document-upload GUI's own list.
    """
    repository = SqlAlchemyDocumentRepository(session)

    return ListDocuments(repository=repository)


def build_delete_document(session: Session) -> DeleteDocument:
    """Wire a fully real DeleteDocument use case for one unit of work.

    Batch 10b — the Admin document-delete action's cascade cleanup:
    Qdrant vectors, Chunk rows, the raw MinIO file, then the Document
    row itself.
    """
    document_repository = SqlAlchemyDocumentRepository(session)
    chunk_repository = SqlAlchemyChunkRepository(session)

    settings = get_settings().object_storage
    object_storage = MinioObjectStorageClient(
        endpoint=settings.endpoint,
        access_key=settings.access_key,
        secret_key=settings.secret_key,
        bucket=settings.bucket,
    )

    return DeleteDocument(
        document_repository=document_repository,
        chunk_repository=chunk_repository,
        object_storage=object_storage,
        vector_store=build_vector_store(),
    )


def build_process_document(session: Session) -> ProcessDocument:
    """Wire a fully real ProcessDocument use case for one unit of work.

    Batch-04 (ADR-013). Called from
    `infrastructure/background/process_document_task.py`'s Celery task,
    not from an HTTP request — but the contract is identical either way
    (a `Session` in, a fully-wired use case out), so this needs no
    special-casing for its caller being a worker instead of a route
    handler.
    """
    document_repository = SqlAlchemyDocumentRepository(session)
    chunk_repository = SqlAlchemyChunkRepository(session)

    settings = get_settings().object_storage
    object_storage = MinioObjectStorageClient(
        endpoint=settings.endpoint,
        access_key=settings.access_key,
        secret_key=settings.secret_key,
        bucket=settings.bucket,
    )

    document_extractor = MultiFormatDocumentExtractor()

    return ProcessDocument(
        document_repository=document_repository,
        chunk_repository=chunk_repository,
        object_storage=object_storage,
        document_extractor=document_extractor,
        embedding_client=build_embedding_client(),
        vector_store=build_vector_store(),
    )
