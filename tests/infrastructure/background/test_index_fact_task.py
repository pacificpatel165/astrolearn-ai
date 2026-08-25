"""Integration test for the real IndexFact Celery task (Batch 05) — end
to end against real Postgres and real Qdrant.

Same skip-if-unreachable, `.apply()`-based pattern
`test_process_document_task.py` already established, minus MinIO (this
task never touches object storage) — see that file's own docstring for
the full rationale, including the real `sentence-transformers` model
load this test also exercises.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError

from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.value_objects import FactContent, Topic
from infrastructure.background.index_fact_task import index_fact_task
from infrastructure.config import get_settings
from infrastructure.exceptions import VectorStoreException
from infrastructure.persistence import (
    Base,
    FactModel,
    SqlAlchemyFactRepository,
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
            "configured in .env — skipping IndexFact task integration "
            "tests."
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
            "configured in .env — skipping IndexFact task integration "
            "tests."
        )

    db_engine = create_engine(database_url, future=True)
    Base.metadata.create_all(db_engine)
    initialize_persistence()

    yield db_engine

    db_engine.dispose()


@pytest.fixture
def fact(engine: Engine) -> Iterator[Fact]:
    from infrastructure.persistence import get_session

    session = get_session()

    new_fact = Fact.create(
        content=FactContent.from_string("Mars has two moons: Phobos and Deimos."),
        topic=Topic.from_string("Mars"),
    )
    SqlAlchemyFactRepository(session).save(new_fact)
    session.close()

    yield new_fact

    cleanup_session = get_session()
    cleanup_session.query(FactModel).delete()
    cleanup_session.commit()
    cleanup_session.close()


class TestIndexFactTask:
    def test_indexes_a_real_fact_without_raising(self, fact: Fact) -> None:
        # No status field on Fact to assert against (unlike Document) —
        # this test's whole job is proving the task runs end to end
        # against real Postgres/Qdrant/sentence-transformers without
        # raising. `IndexFact`'s own unit tests (mocked ports) already
        # cover the actual upsert payload shape.
        index_fact_task.apply(args=[str(fact.id)])
