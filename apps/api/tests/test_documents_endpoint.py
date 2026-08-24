"""Integration tests for POST /documents against a real FastAPI app
(Knowledge Batch-03, ADR-013).

Same non-hermetic pattern as test_facts_endpoints.py, extended: this
endpoint's composition (`build_upload_document`) wires real MinIO and
Celery/Redis adapters, not just Postgres — `conftest.py`'s shared
`client` fixture only guarantees Postgres is reachable, so this file
adds its own module-scoped check for the other two and skips if either
is unreachable, same reasoning every other skip-if-unreachable fixture
in this project already follows.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from infrastructure.background import celery_app
from infrastructure.config import get_settings
from infrastructure.exceptions import ObjectStorageException
from infrastructure.object_storage import MinioObjectStorageClient
from kombu.exceptions import OperationalError


@pytest.fixture(scope="module", autouse=True)
def _require_minio_and_redis() -> None:
    settings = get_settings()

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
            "configured in .env — skipping POST /documents integration "
            "tests."
        )

    try:
        with celery_app.connection() as connection:
            connection.ensure_connection(max_retries=1)
    except OperationalError:
        pytest.skip(
            "Redis is not reachable at the CACHE__* settings configured "
            "in .env — skipping POST /documents integration tests."
        )


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


class TestUploadDocumentEndpoint:
    def test_admin_can_upload_a_document(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/documents",
            files={"file": ("black-holes.html", b"<html>content</html>", "text/html")},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 202, response.text
        body = response.json()
        assert body["source_format"] == "HTML"
        assert body["status"] == "PENDING"
        assert "id" in body
        assert "created_at" in body

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post(
            "/documents", files={"file": ("notes.txt", b"content", "text/plain")}
        )

        assert response.status_code == 401

    def test_rejects_an_unsupported_extension_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/documents",
            files={"file": ("report.docx", b"content", "application/octet-stream")},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422
