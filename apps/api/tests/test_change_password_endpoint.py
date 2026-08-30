"""Integration test for POST /identities/{id}/change-password against a
real FastAPI app. Same non-hermetic, skip-if-Postgres-unreachable
pattern as the other apps/api integration tests; fixtures live in
conftest.py.

change-password itself stays unprotected (Batch-24 deliberately left it
that way — see apps/api/routers/identity.py's module docstring), but its
one success test still needs to activate the identity to prove the new
password logs in, and activate is now Admin-only.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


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


class TestChangePasswordEndpoint:
    def test_change_password_returns_200_and_the_new_password_authenticates(
        self, client: TestClient, admin_token: str
    ) -> None:
        email = "change.password@example.com"
        identity_id = _register(client, email)
        new_password = "a-brand-new-password"

        response = client.post(
            f"/identities/{identity_id}/change-password",
            json={"current_password": _PASSWORD, "new_password": new_password},
        )

        assert response.status_code == 200
        assert response.json()["id"] == identity_id

        # Prove the change actually took effect: activate, then log in
        # with the new password (old one should no longer work).
        activate_response = client.post(
            f"/identities/{identity_id}/activate",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert activate_response.status_code == 200

        login_with_new = client.post(
            "/identities/authenticate",
            json={"email": email, "password": new_password},
        )
        assert login_with_new.status_code == 200

        login_with_old = client.post(
            "/identities/authenticate",
            json={"email": email, "password": _PASSWORD},
        )
        assert login_with_old.status_code == 401

    def test_change_password_rejects_wrong_current_password_with_401(
        self, client: TestClient
    ) -> None:
        identity_id = _register(client, "wrong.current@example.com")

        response = client.post(
            f"/identities/{identity_id}/change-password",
            json={
                "current_password": "not-the-right-password",
                "new_password": "a-brand-new-password",
            },
        )

        assert response.status_code == 401

    def test_change_password_rejects_a_weak_new_password_with_422(
        self, client: TestClient
    ) -> None:
        identity_id = _register(client, "weak.new.password@example.com")

        response = client.post(
            f"/identities/{identity_id}/change-password",
            json={"current_password": _PASSWORD, "new_password": "short"},
        )

        assert response.status_code == 422

    def test_change_password_rejects_the_same_password_with_422(
        self, client: TestClient
    ) -> None:
        identity_id = _register(client, "same.password@example.com")

        response = client.post(
            f"/identities/{identity_id}/change-password",
            json={"current_password": _PASSWORD, "new_password": _PASSWORD},
        )

        assert response.status_code == 422

    def test_change_password_rejects_an_unknown_id_with_404(
        self, client: TestClient
    ) -> None:
        response = client.post(
            f"/identities/{uuid4()}/change-password",
            json={
                "current_password": _PASSWORD,
                "new_password": "a-brand-new-password",
            },
        )

        assert response.status_code == 404
