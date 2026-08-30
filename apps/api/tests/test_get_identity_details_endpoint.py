"""Integration test for GET /identities/{id} against a real FastAPI app.
Same non-hermetic, skip-if-Postgres-unreachable pattern as the other
apps/api integration tests; fixtures live in conftest.py.

Batch-24: this endpoint is now Admin-only (`require_admin`) — closing
the gap flagged since Batch-21, where any caller who knew or guessed a
valid identity id could fetch that identity's details.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


class TestGetIdentityDetailsEndpoint:
    def test_get_returns_200_with_the_identity(
        self, client: TestClient, admin_token: str
    ) -> None:
        register_response = client.post(
            "/identities",
            json={
                "email": "details.lookup@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
            },
        )
        assert register_response.status_code == 201
        identity_id = register_response.json()["id"]

        response = client.get(
            f"/identities/{identity_id}", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 200
        body = response.json()
        assert body["id"] == identity_id
        assert body["email"] == "details.lookup@example.com"
        assert body["status"] == "PENDING_VERIFICATION"

    def test_get_rejects_an_unknown_id_with_404(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.get(
            f"/identities/{uuid4()}", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 404

    def test_get_rejects_a_malformed_id_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.get(
            "/identities/not-a-uuid", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 422

    def test_get_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get(f"/identities/{uuid4()}")

        assert response.status_code == 401

    def test_get_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        register_response = client.post(
            "/identities",
            json={
                "email": "non.admin.lookup@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
            },
        )
        assert register_response.status_code == 201
        target_id = register_response.json()["id"]

        activate_response = client.post(
            f"/identities/{target_id}/activate", headers=_admin_headers(admin_token)
        )
        assert activate_response.status_code == 200

        login_response = client.post(
            "/identities/authenticate",
            json={"email": "non.admin.lookup@example.com", "password": _PASSWORD},
        )
        assert login_response.status_code == 200
        student_token = login_response.json()["access_token"]

        response = client.get(
            f"/identities/{target_id}",
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403
