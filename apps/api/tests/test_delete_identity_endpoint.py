"""Integration test for DELETE /identities/{id} against a real FastAPI
app. Same non-hermetic, skip-if-Postgres-unreachable pattern as the
other apps/api integration tests; fixtures live in conftest.py.

Batch-37: Admin-only (`require_admin`), only PENDING_VERIFICATION/
DEACTIVATED identities can be deleted.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


def _register(client: TestClient, email: str) -> str:
    response = client.post(
        "/identities",
        json={
            "email": email,
            "password": _PASSWORD,
            "actor_type": "USER",
            "display_name": "Test User",
        },
    )
    assert response.status_code == 201
    identity_id: str = response.json()["id"]
    return identity_id


class TestDeleteIdentityEndpoint:
    def test_delete_a_pending_identity_returns_204(
        self, client: TestClient, admin_token: str
    ) -> None:
        identity_id = _register(client, "pending.to.delete@example.com")

        response = client.delete(
            f"/identities/{identity_id}", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 204

    def test_deleted_identity_is_actually_gone(
        self, client: TestClient, admin_token: str
    ) -> None:
        identity_id = _register(client, "gone.after.delete@example.com")

        client.delete(f"/identities/{identity_id}", headers=_admin_headers(admin_token))

        lookup = client.get(
            f"/identities/{identity_id}", headers=_admin_headers(admin_token)
        )
        assert lookup.status_code == 404

    def test_delete_frees_the_email_for_reregistration(
        self, client: TestClient, admin_token: str
    ) -> None:
        """The actual motivating scenario for this whole batch."""
        email = "reregister.after.reject@example.com"
        identity_id = _register(client, email)

        # Reject (same mechanism the /pending page's Reject button uses).
        reject_response = client.post(
            f"/identities/{identity_id}/deactivate", headers=_admin_headers(admin_token)
        )
        assert reject_response.status_code == 200

        delete_response = client.delete(
            f"/identities/{identity_id}", headers=_admin_headers(admin_token)
        )
        assert delete_response.status_code == 204

        second_attempt = client.post(
            "/identities",
            json={
                "email": email,
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
            },
        )
        assert second_attempt.status_code == 201

    def test_delete_a_deactivated_identity_returns_204(
        self, client: TestClient, admin_token: str
    ) -> None:
        identity_id = _register(client, "deactivated.to.delete@example.com")
        client.post(
            f"/identities/{identity_id}/deactivate", headers=_admin_headers(admin_token)
        )

        response = client.delete(
            f"/identities/{identity_id}", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 204

    def test_delete_an_active_identity_returns_409(
        self, client: TestClient, admin_token: str
    ) -> None:
        identity_id = _register(client, "active.cannot.delete@example.com")
        activate_response = client.post(
            f"/identities/{identity_id}/activate", headers=_admin_headers(admin_token)
        )
        assert activate_response.status_code == 200

        response = client.delete(
            f"/identities/{identity_id}", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 409

    def test_delete_rejects_an_unknown_id_with_404(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.delete(
            f"/identities/{uuid4()}", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 404

    def test_delete_rejects_a_malformed_id_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.delete(
            "/identities/not-a-uuid", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 422

    def test_delete_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.delete(f"/identities/{uuid4()}")

        assert response.status_code == 401

    def test_delete_rejects_a_non_admin_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        identity_id = _register(client, "student.cannot.delete@example.com")
        client.post(
            f"/identities/{identity_id}/activate", headers=_admin_headers(admin_token)
        )
        login_response = client.post(
            "/identities/authenticate",
            json={
                "email": "student.cannot.delete@example.com",
                "password": _PASSWORD,
            },
        )
        assert login_response.status_code == 200
        student_token = login_response.json()["access_token"]

        response = client.delete(
            f"/identities/{identity_id}",
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403
