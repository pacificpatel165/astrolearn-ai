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
from kombu.exceptions import OperationalError

from infrastructure.background import celery_app
from infrastructure.config import get_settings
from infrastructure.exceptions import ObjectStorageException, VectorStoreException
from infrastructure.object_storage import MinioObjectStorageClient
from infrastructure.vector_store import QdrantVectorStoreClient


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


@pytest.fixture(scope="module", autouse=True)
def _require_qdrant() -> None:
    """Batch 10b: `DELETE /documents/{id}` now calls through to a real
    `VectorStore.delete()` (its cascade cleanup) — same reasoning
    `test_conversation_endpoints.py`'s own Qdrant-reachability guard
    gives, just for the delete direction instead of search.
    """
    settings = get_settings().vector_store

    try:
        QdrantVectorStoreClient(
            host=settings.host,
            port=settings.port,
            collection_name=settings.collection_name,
            vector_size=settings.vector_size,
        ).list_collections()
    except VectorStoreException:
        pytest.skip(
            "Qdrant is not reachable at the VECTOR_STORE__* settings "
            "configured in .env — skipping DELETE /documents integration "
            "tests."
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
        assert body["original_filename"] == "black-holes.html"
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


def _login_a_fresh_student(client: TestClient, admin_token: str, *, email: str) -> str:
    """Register + Admin-activate + log in a brand-new Student — same
    shape `test_facts_endpoints.py`'s own helper uses to prove an
    endpoint's behavior for a non-Admin caller.
    """
    register_response = client.post(
        "/identities",
        json={
            "email": email,
            "password": "a-strong-password",
            "actor_type": "USER",
            "display_name": "Test User",
        },
    )
    assert register_response.status_code == 201, register_response.text
    identity_id = register_response.json()["id"]

    activate_response = client.post(
        f"/identities/{identity_id}/activate", headers=_admin_headers(admin_token)
    )
    assert activate_response.status_code == 200, activate_response.text

    login_response = client.post(
        "/identities/authenticate",
        json={"email": email, "password": "a-strong-password"},
    )
    assert login_response.status_code == 200, login_response.text

    return login_response.json()["access_token"]


class TestListDocumentsEndpoint:
    """Batch 10 — the Admin document-upload GUI's own list."""

    def test_admin_can_list_documents(
        self, client: TestClient, admin_token: str
    ) -> None:
        upload_response = client.post(
            "/documents",
            files={"file": ("black-holes.html", b"<html>content</html>", "text/html")},
            headers=_admin_headers(admin_token),
        )
        assert upload_response.status_code == 202, upload_response.text
        uploaded_id = upload_response.json()["id"]

        response = client.get("/documents", headers=_admin_headers(admin_token))

        assert response.status_code == 200, response.text
        body = response.json()
        assert any(document["id"] == uploaded_id for document in body)

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/documents")

        assert response.status_code == 401

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="non.admin.lister@example.com"
        )

        response = client.get(
            "/documents", headers={"Authorization": f"Bearer {student_token}"}
        )

        assert response.status_code == 403


class TestDeleteDocumentEndpoint:
    """Batch 10b — the Admin document-delete action."""

    def test_admin_can_delete_a_document(
        self, client: TestClient, admin_token: str
    ) -> None:
        upload_response = client.post(
            "/documents",
            files={"file": ("black-holes.html", b"<html>content</html>", "text/html")},
            headers=_admin_headers(admin_token),
        )
        assert upload_response.status_code == 202, upload_response.text
        document_id = upload_response.json()["id"]

        delete_response = client.delete(
            f"/documents/{document_id}", headers=_admin_headers(admin_token)
        )

        assert delete_response.status_code == 204, delete_response.text

        list_response = client.get("/documents", headers=_admin_headers(admin_token))
        assert all(document["id"] != document_id for document in list_response.json())

    def test_rejects_an_unknown_id_with_404(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.delete(
            "/documents/11111111-1111-1111-1111-111111111111",
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 404

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.delete("/documents/11111111-1111-1111-1111-111111111111")

        assert response.status_code == 401

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="non.admin.deleter@example.com"
        )

        response = client.delete(
            "/documents/11111111-1111-1111-1111-111111111111",
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403
