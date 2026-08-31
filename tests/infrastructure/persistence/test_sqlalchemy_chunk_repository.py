"""Integration tests for SqlAlchemyChunkRepository (Knowledge Batch-02).

Same non-hermetic, skip-if-Postgres-unreachable pattern as
test_sqlalchemy_fact_repository.py. `chunks` has a real foreign key
into `documents` (ON DELETE CASCADE) — every test here saves a real
Document first, same as a real ProcessDocument use case (Batch-04)
would, so the FK constraint is never violated.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.knowledge.src.aggregates import Chunk, Document
from domains.knowledge.src.repositories import ChunkRepository
from domains.knowledge.src.value_objects import (
    ChunkContent,
    ChunkId,
    DocumentFormat,
    DocumentId,
)
from infrastructure.config import get_settings
from infrastructure.persistence import (
    Base,
    ChunkModel,
    DocumentModel,
    SqlAlchemyChunkRepository,
    SqlAlchemyDocumentRepository,
)


def _make_chunk(
    document_id: DocumentId, sequence_number: int = 0, content: str = "chunk text"
) -> Chunk:
    return Chunk.create(
        document_id=document_id,
        sequence_number=sequence_number,
        content=ChunkContent.from_string(content),
    )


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
            "configured in .env — skipping SqlAlchemyChunkRepository "
            "integration tests."
        )

    db_engine = create_engine(database_url, future=True)
    Base.metadata.create_all(db_engine)

    yield db_engine

    db_engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    db_session = session_factory()

    yield db_session

    db_session.rollback()
    # chunks first — documents.id is referenced by chunks.document_id
    # (ON DELETE CASCADE covers a real delete, but this teardown does a
    # bulk `.delete()` query, which bypasses ORM-level cascade handling
    # the same way `test_sqlalchemy_fact_repository.py`'s teardown
    # already does for its own tables).
    db_session.query(ChunkModel).delete()
    db_session.query(DocumentModel).delete()
    db_session.commit()
    db_session.close()


def _save_document(session: Session) -> DocumentId:
    document = Document.create(
        source_format=DocumentFormat.HTML,
        object_key="documents/test.html",
        original_filename="test.html",
    )
    SqlAlchemyDocumentRepository(session).save(document)
    return document.id


class TestSatisfiesPort:
    def test_sqlalchemy_chunk_repository_satisfies_chunk_repository_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(SqlAlchemyChunkRepository(session), ChunkRepository)


class TestSaveManyAndFindByDocumentId:
    def test_save_many_then_find_by_document_id_returns_them_in_order(
        self, session: Session
    ) -> None:
        document_id = _save_document(session)
        repository = SqlAlchemyChunkRepository(session)
        second = _make_chunk(document_id, sequence_number=1, content="second chunk")
        first = _make_chunk(document_id, sequence_number=0, content="first chunk")

        repository.save_many([second, first])

        found = repository.find_by_document_id(document_id)

        assert [chunk.id for chunk in found] == [first.id, second.id]

    def test_returns_only_chunks_matching_the_document(self, session: Session) -> None:
        document_id = _save_document(session)
        other_document_id = _save_document(session)
        repository = SqlAlchemyChunkRepository(session)
        matching = _make_chunk(document_id)
        other = _make_chunk(other_document_id)

        repository.save_many([matching, other])

        found = repository.find_by_document_id(document_id)

        assert [chunk.id for chunk in found] == [matching.id]

    def test_returns_empty_list_when_nothing_saved(self, session: Session) -> None:
        document_id = _save_document(session)
        repository = SqlAlchemyChunkRepository(session)

        assert repository.find_by_document_id(document_id) == []


class TestSaveManyDoesNotDuplicate:
    def test_saving_the_same_chunks_twice_does_not_duplicate_rows(
        self, session: Session
    ) -> None:
        document_id = _save_document(session)
        repository = SqlAlchemyChunkRepository(session)
        chunk = _make_chunk(document_id)

        repository.save_many([chunk])
        repository.save_many([chunk])

        row_count = session.query(ChunkModel).count()

        assert row_count == 1


class TestFindById:
    def test_returns_the_matching_chunk(self, session: Session) -> None:
        document_id = _save_document(session)
        repository = SqlAlchemyChunkRepository(session)
        chunk = _make_chunk(document_id)

        repository.save_many([chunk])
        found = repository.find_by_id(chunk.id)

        assert found is not None
        assert found.id == chunk.id
        assert found.content.value == chunk.content.value

    def test_returns_none_when_not_found(self, session: Session) -> None:
        repository = SqlAlchemyChunkRepository(session)

        assert repository.find_by_id(ChunkId.new()) is None


class TestDeleteByDocumentId:
    def test_deletes_only_chunks_matching_the_document(self, session: Session) -> None:
        document_id = _save_document(session)
        other_document_id = _save_document(session)
        repository = SqlAlchemyChunkRepository(session)
        matching = _make_chunk(document_id)
        other = _make_chunk(other_document_id)
        repository.save_many([matching, other])

        repository.delete_by_document_id(document_id)

        assert repository.find_by_document_id(document_id) == []
        assert repository.find_by_id(other.id) is not None

    def test_is_a_no_op_when_nothing_matches(self, session: Session) -> None:
        document_id = _save_document(session)
        repository = SqlAlchemyChunkRepository(session)

        repository.delete_by_document_id(document_id)  # must not raise
