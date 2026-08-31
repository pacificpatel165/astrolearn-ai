"""Integration tests for SqlAlchemyDocumentRepository (Knowledge Batch-02).

Same non-hermetic, skip-if-Postgres-unreachable pattern as
test_sqlalchemy_fact_repository.py; see that file's own docstring for
the full rationale. Separate engine/session fixtures here rather than
sharing theirs, since `documents` is independent of `facts` and each
test file should be runnable on its own.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.knowledge.src.aggregates import Document
from domains.knowledge.src.repositories import DocumentRepository
from domains.knowledge.src.value_objects import DocumentFormat, DocumentId
from infrastructure.config import get_settings
from infrastructure.persistence import Base, DocumentModel, SqlAlchemyDocumentRepository


def _make_document(source_format: DocumentFormat = DocumentFormat.HTML) -> Document:
    return Document.create(
        source_format=source_format,
        object_key="documents/test.html",
        original_filename="test.html",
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
            "configured in .env — skipping SqlAlchemyDocumentRepository "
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
    db_session.query(DocumentModel).delete()
    db_session.commit()
    db_session.close()


class TestSatisfiesPort:
    def test_sqlalchemy_document_repository_satisfies_document_repository_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(SqlAlchemyDocumentRepository(session), DocumentRepository)


class TestSaveAndFindById:
    def test_save_then_find_by_id_round_trips_the_document(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyDocumentRepository(session)
        document = _make_document()

        repository.save(document)
        found = repository.find_by_id(document.id)

        assert found is not None
        assert found.id == document.id
        assert found.source_format == document.source_format
        assert found.object_key == document.object_key
        assert found.status == document.status
        assert found.original_filename == document.original_filename
        assert found.created_at == document.created_at

    def test_find_by_id_returns_none_when_not_found(self, session: Session) -> None:
        repository = SqlAlchemyDocumentRepository(session)

        assert repository.find_by_id(DocumentId.new()) is None


class TestSaveDoesNotDuplicate:
    def test_saving_the_same_document_twice_does_not_duplicate_the_row(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyDocumentRepository(session)
        document = _make_document()

        repository.save(document)
        repository.save(document)

        row_count = session.query(DocumentModel).count()

        assert row_count == 1


class TestSaveUpdatesAnExistingRow:
    def test_status_transition_is_persisted_on_the_same_row(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyDocumentRepository(session)
        document = _make_document()
        repository.save(document)

        document.mark_processing()
        document.mark_ready(title="Black Holes", published_at=None)
        repository.save(document)

        found = repository.find_by_id(document.id)

        assert found is not None
        assert found.status == document.status
        assert found.title == "Black Holes"
        assert session.query(DocumentModel).count() == 1

    def test_failure_message_is_persisted(self, session: Session) -> None:
        repository = SqlAlchemyDocumentRepository(session)
        document = _make_document()
        repository.save(document)

        document.mark_failed(error_message="trafilatura returned no content")
        repository.save(document)

        found = repository.find_by_id(document.id)

        assert found is not None
        assert found.status == document.status
        assert found.error_message == "trafilatura returned no content"


class TestFindAll:
    def test_save_then_find_all_returns_the_document(self, session: Session) -> None:
        repository = SqlAlchemyDocumentRepository(session)
        document = _make_document()

        repository.save(document)
        results = repository.find_all()

        assert [found.id for found in results] == [document.id]

    def test_find_all_returns_empty_list_when_nothing_saved(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyDocumentRepository(session)

        assert repository.find_all() == []

    def test_find_all_orders_oldest_created_at_first(self, session: Session) -> None:
        repository = SqlAlchemyDocumentRepository(session)

        first = _make_document()
        repository.save(first)
        second = _make_document(source_format=DocumentFormat.PDF)
        repository.save(second)

        results = repository.find_all()

        assert [found.id for found in results] == [first.id, second.id]


class TestDelete:
    def test_delete_removes_the_row(self, session: Session) -> None:
        repository = SqlAlchemyDocumentRepository(session)
        document = _make_document()
        repository.save(document)

        repository.delete(document.id)

        assert repository.find_by_id(document.id) is None
        assert session.query(DocumentModel).count() == 0

    def test_delete_is_a_no_op_when_not_found(self, session: Session) -> None:
        repository = SqlAlchemyDocumentRepository(session)

        repository.delete(DocumentId.new())  # must not raise
