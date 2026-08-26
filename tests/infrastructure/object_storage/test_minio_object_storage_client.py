"""Integration tests for MinioObjectStorageClient (Batch 00, ADR-013).

Same non-hermetic, skip-if-unreachable pattern
tests/infrastructure/persistence/test_sqlalchemy_quiz_attempt_repository.py
already established — a local Docker service (MinIO here, Postgres
there) has to actually be up for these to mean anything, so a missing
one skips rather than fails.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from infrastructure.config import get_settings
from infrastructure.exceptions import ObjectStorageException
from infrastructure.object_storage import MinioObjectStorageClient


@pytest.fixture(scope="module")
def client() -> Iterator[MinioObjectStorageClient]:
    settings = get_settings()

    minio_client = MinioObjectStorageClient(
        endpoint=settings.object_storage.endpoint,
        access_key=settings.object_storage.access_key,
        secret_key=settings.object_storage.secret_key,
        bucket=settings.object_storage.bucket,
    )

    try:
        minio_client.ensure_bucket_exists()
    except ObjectStorageException:
        pytest.skip(
            "MinIO is not reachable at the OBJECT_STORAGE__* settings "
            "configured in .env — skipping MinioObjectStorageClient "
            "integration tests."
        )

    yield minio_client


def test_ensure_bucket_exists_is_idempotent(
    client: MinioObjectStorageClient,
) -> None:
    # Calling it a second time must not raise — the bucket already
    # exists from the fixture's own call.
    client.ensure_bucket_exists()


def test_put_object_then_get_object_round_trips(
    client: MinioObjectStorageClient,
) -> None:
    key = "batch-00/test-round-trip.txt"
    data = b"AstroLearn AI Batch 00 object storage round trip."

    client.put_object(key, data, content_type="text/plain")

    retrieved = client.get_object(key)

    assert retrieved == data


def test_delete_object_then_get_object_raises(
    client: MinioObjectStorageClient,
) -> None:
    key = "batch-10b/test-delete.txt"
    client.put_object(key, b"delete me", content_type="text/plain")

    client.delete_object(key)

    with pytest.raises(ObjectStorageException):
        client.get_object(key)


def test_delete_object_is_idempotent(client: MinioObjectStorageClient) -> None:
    key = "batch-10b/never-existed.txt"

    # Must not raise, even though nothing was ever put under this key —
    # same idempotent-delete behavior S3-compatible stores give natively.
    client.delete_object(key)
