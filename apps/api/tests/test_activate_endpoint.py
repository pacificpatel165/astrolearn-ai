"""Integration test for POST /identities/{id}/activate against a real
FastAPI app. Same non-hermetic, skip-if-Postgres-unreachable pattern as
the other apps/api integration tests; `engine`/`session`/`client`
fixtures live in conftest.py.

Batch-24: activate is now Admin-only (`require_admin`), so every call
needs the `admin_token` fixture's bearer token in an Authorization
header. The 401-vs-403 distinction gets its own test class here.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


class TestActivateEndpoint:
    def test_activate_returns_200_with_the_activated_identity(
        self, client: TestClient, admin_token: str
    ) -> None:
        register_response = client.post(
            "/identities",
            json={
                "email": "to.activate@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
            },
        )
        assert register_response.status_code == 201
        identity_id = register_response.json()["id"]

        response = client.post(
            f"/identities/{identity_id}/activate", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 200
        assert response.json()["status"] == "ACTIVE"

    def test_activate_rejects_an_unknown_id_with_404(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            f"/identities/{uuid4()}/activate", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 404

    def test_activate_rejects_a_malformed_id_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/identities/not-a-uuid/activate", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 422


class TestActivateEndpointAuthorization:
    def test_activate_rejects_a_missing_token_with_401(
        self, client: TestClient
    ) -> None:
        response = client.post(f"/identities/{uuid4()}/activate")

        assert response.status_code == 401

    def test_activate_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        # Register + activate a plain Student identity (using the Admin
        # token, since activate itself is Admin-only), then prove that
        # identity's own token can't activate anyone else.
        register_response = client.post(
            "/identities",
            json={
                "email": "non.admin.activator@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
            },
        )
        assert register_response.status_code == 201
        student_id = register_response.json()["id"]

        activate_response = client.post(
            f"/identities/{student_id}/activate", headers=_admin_headers(admin_token)
        )
        assert activate_response.status_code == 200

        login_response = client.post(
            "/identities/authenticate",
            json={"email": "non.admin.activator@example.com", "password": _PASSWORD},
        )
        assert login_response.status_code == 200
        student_token = login_response.json()["access_token"]

        response = client.post(
            f"/identities/{uuid4()}/activate",
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403
