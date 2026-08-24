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

    # Batch 00 has no collection creation yet (Batch 05's scope) — this
    # only proves the call round-trips against a real Qdrant instance,
    # not any particular collection's existence.
    assert isinstance(collections, list)
    assert all(isinstance(name, str) for name in collections)
