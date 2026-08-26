"""Integration tests for QdrantVectorStoreClient (Batch 00, ADR-013).

Same non-hermetic, skip-if-unreachable pattern
tests/infrastructure/persistence/test_sqlalchemy_quiz_attempt_repository.py
already established — Qdrant has to actually be up for this to mean
anything.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from qdrant_client import QdrantClient as RawQdrantClient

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

    # Batch 08 fix: `.env.test`'s VECTOR_STORE__COLLECTION_NAME now
    # points this suite at its own dedicated collection, not .env's
    # real dev one — but a real Qdrant collection persists across
    # pytest runs same as it would for any dev/CI environment, so
    # without this it would still silently accumulate stray points
    # across runs and eventually reintroduce the same tie/flakiness
    # this fixture exists to prevent. Deleted via a raw QdrantClient,
    # not through the `VectorStore` port — no real caller needs a
    # delete capability yet ("add it when something asks for it"),
    # same reasoning conftest.py's own raw-model teardown uses for
    # Postgres instead of going through a repository.
    raw_client = RawQdrantClient(
        host=settings.vector_store.host, port=settings.vector_store.port
    )
    if raw_client.collection_exists(settings.vector_store.collection_name):
        raw_client.delete_collection(settings.vector_store.collection_name)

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


class TestSearch:
    """Batch 07 (ADR-013 point 7). A zero vector is used throughout —
    Qdrant's cosine similarity against an all-zero indexed vector is
    still well-defined (score 0.0, since cosine similarity divides by
    each vector's own magnitude), so these tests don't need a real
    embedding to prove search returns ranked results with the right
    shape.
    """

    def test_search_returns_the_upserted_point(
        self, client: QdrantVectorStoreClient
    ) -> None:
        client.ensure_collection()
        vector_size = get_settings().vector_store.vector_size
        source_id = "33333333-3333-3333-3333-333333333333"

        client.upsert(
            source_type="fact",
            source_id=source_id,
            topic="Mars",
            vector=[1.0] * vector_size,
        )

        results = client.search(vector=[1.0] * vector_size, limit=1)

        assert len(results) == 1
        assert results[0].source_type == "fact"
        assert results[0].source_id == source_id
        assert results[0].topic == "Mars"
        assert isinstance(results[0].score, float)

    def test_search_respects_the_limit(self, client: QdrantVectorStoreClient) -> None:
        client.ensure_collection()
        vector_size = get_settings().vector_store.vector_size

        for suffix in ("4", "5"):
            client.upsert(
                source_type="chunk",
                source_id=f"4444444{suffix}-4444-4444-4444-444444444444",
                topic=None,
                vector=[0.5] * vector_size,
            )

        results = client.search(vector=[0.5] * vector_size, limit=1)

        assert len(results) == 1


def _alternating_vector(vector_size: int) -> list[float]:
    """A [1.0, 0.0, 1.0, 0.0, ...] vector — genuinely distinct in
    *direction*, not just magnitude, from the constant vectors every
    other test class in this module upserts ([0.0]/[0.5]/[1.0] * size).

    Real bug this fixed (Batch 10b): cosine similarity is scale-
    invariant, so a first attempt using `[2.0] * size` was flagged as
    an exact match (cosine 1.0) against `TestSearch`'s own `[0.5] *
    size` point too — every nonzero constant vector points in the same
    direction, just scaled, so "pick a different number" alone doesn't
    make a point distinguishable. This module's fixture shares one
    collection across the whole file, so every test class's points
    coexist; a direction nothing else here uses is what actually keeps
    "is our point still findable" meaningful regardless of run order.
    """
    return [1.0 if index % 2 == 0 else 0.0 for index in range(vector_size)]


class TestDelete:
    """Batch 10b (Admin document-delete's cascade cleanup)."""

    def test_delete_removes_the_point(self, client: QdrantVectorStoreClient) -> None:
        client.ensure_collection()
        vector = _alternating_vector(get_settings().vector_store.vector_size)
        source_id = "66666666-6666-6666-6666-666666666666"

        client.upsert(
            source_type="chunk", source_id=source_id, topic=None, vector=vector
        )
        before = client.search(vector=vector, limit=1)
        assert before[0].source_id == source_id

        client.delete(source_ids=[source_id])

        after = client.search(vector=vector, limit=5)
        assert not any(result.source_id == source_id for result in after)

    def test_delete_is_a_no_op_for_an_unknown_id(
        self, client: QdrantVectorStoreClient
    ) -> None:
        client.ensure_collection()

        # Must not raise, even though this id was never indexed.
        client.delete(source_ids=["77777777-7777-7777-7777-777777777777"])

    def test_delete_with_empty_list_is_a_no_op(
        self, client: QdrantVectorStoreClient
    ) -> None:
        # Must not raise, and must not require the collection to exist —
        # the early `if not source_ids: return` skips the Qdrant call
        # entirely.
        client.delete(source_ids=[])
