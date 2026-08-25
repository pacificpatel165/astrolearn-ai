"""Integration tests for QdrantVectorStoreClient (Batch 00, ADR-013).

Same non-hermetic, skip-if-unreachable pattern
tests/infrastructure/persistence/test_sqlalchemy_quiz_attempt_repository.py
already established — Qdrant has to actually be up for this to mean
anything.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from infrastructure.config import get_settings
from infrastructure.exceptions import VectorStoreException
from infrastructure.vector_store import QdrantVectorStoreClient


@pytest.fixture(scope="module")
def client() -> Iterator[QdrantVectorStoreClient]:
    settings = get_settings()

    qdrant_client = QdrantVectorStoreClient(
        host=settings.vector_store.host,
        port=settings.vector_store.port,
        collection_name=settings.vector_store.collection_name,
        vector_size=settings.vector_store.vector_size,
    )

    try:
        qdrant_client.list_collections()
    except VectorStoreException:
        pytest.skip(
            "Qdrant is not reachable at the VECTOR_STORE__* settings "
            "configured in .env — skipping QdrantVectorStoreClient "
            "integration tests."
        )

    yield qdrant_client


def test_list_collections_returns_a_list_of_names(
    client: QdrantVectorStoreClient,
) -> None:
    collections = client.list_collections()

    assert isinstance(collections, list)
    assert all(isinstance(name, str) for name in collections)


class TestEnsureCollection:
    def test_ensure_collection_creates_it_if_missing(
        self, client: QdrantVectorStoreClient
    ) -> None:
        client.ensure_collection()

        settings = get_settings()
        assert settings.vector_store.collection_name in client.list_collections()

    def test_ensure_collection_is_idempotent(
        self, client: QdrantVectorStoreClient
    ) -> None:
        client.ensure_collection()
        client.ensure_collection()  # must not raise the second time


class TestUpsert:
    def test_upsert_then_list_collections_still_includes_it(
        self, client: QdrantVectorStoreClient
    ) -> None:
        client.ensure_collection()

        client.upsert(
            source_type="chunk",
            source_id="11111111-1111-1111-1111-111111111111",
            topic=None,
            vector=[0.0] * get_settings().vector_store.vector_size,
        )

        settings = get_settings()
        assert settings.vector_store.collection_name in client.list_collections()

    def test_upsert_accepts_a_fact_with_a_topic(
        self, client: QdrantVectorStoreClient
    ) -> None:
        client.ensure_collection()

        client.upsert(
            source_type="fact",
            source_id="22222222-2222-2222-2222-222222222222",
            topic="Mars",
            vector=[0.0] * get_settings().vector_store.vector_size,
        )
