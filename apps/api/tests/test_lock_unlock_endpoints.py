"""Integration tests for POST /identities/{id}/lock and
POST /identities/{id}/unlock against a real FastAPI app. Same
non-hermetic, skip-if-Postgres-unreachable pattern as the other apps/api
integration tests; fixtures live in conftest.py.

Batch-24: lock and unlock are now Admin-only (`require_admin`).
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


def _activate(client: TestClient, identity_id: str, admin_token: str) -> None:
    response = client.post(
        f"/identities/{identity_id}/activate", headers=_admin_headers(admin_token)
    )
    assert response.status_code == 200


class TestLockEndpoint:
    def test_lock_returns_200_with_the_locked_identity(
        self, client: TestClient, admin_token: str
    ) -> None:
        identity_id = _register(client, "to.lock@example.com")
        _activate(client, identity_id, admin_token)

        response = client.post(
            f"/identities/{identity_id}/lock",
            json={
                "reason": "ADMIN_SECURITY_ACTION",
                "locked_by": "admin@example.com",
            },
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200
        assert response.json()["status"] == "LOCKED"

    def test_lock_rejects_a_not_yet_active_identity_with_409(
        self, client: TestClient, admin_token: str
    ) -> None:
        # Only Active identities can be locked (Identity.lock()'s own
        # rule) — a freshly registered, still-Pending identity can't be.
        identity_id = _register(client, "pending.to.lock@example.com")

        response = client.post(
            f"/identities/{identity_id}/lock",
            json={
                "reason": "ADMIN_SECURITY_ACTION",
                "locked_by": "admin@example.com",
            },
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 409

    def test_lock_rejects_an_invalid_reason_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        identity_id = _register(client, "bad.reason@example.com")
        _activate(client, identity_id, admin_token)

        response = client.post(
            f"/identities/{identity_id}/lock",
            json={"reason": "NOT_A_REAL_REASON", "locked_by": "admin@example.com"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422

    def test_lock_rejects_an_unknown_id_with_404(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            f"/identities/{uuid4()}/lock",
            json={
                "reason": "ADMIN_SECURITY_ACTION",
                "locked_by": "admin@example.com",
            },
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 404

    def test_lock_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post(
            f"/identities/{uuid4()}/lock",
            json={
                "reason": "ADMIN_SECURITY_ACTION",
                "locked_by": "admin@example.com",
            },
        )

        assert response.status_code == 401


class TestUnlockEndpoint:
    def test_unlock_returns_200_with_the_unlocked_identity(
        self, client: TestClient, admin_token: str
    ) -> None:
        identity_id = _register(client, "to.unlock@example.com")
        _activate(client, identity_id, admin_token)
        lock_response = client.post(
            f"/identities/{identity_id}/lock",
            json={
                "reason": "ADMIN_SECURITY_ACTION",
                "locked_by": "admin@example.com",
            },
            headers=_admin_headers(admin_token),
        )
        assert lock_response.status_code == 200

        response = client.post(
            f"/identities/{identity_id}/unlock", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 200
        assert response.json()["status"] == "ACTIVE"

    def test_unlock_rejects_an_unknown_id_with_404(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            f"/identities/{uuid4()}/unlock", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 404

    def test_unlock_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post(f"/identities/{uuid4()}/unlock")

        assert response.status_code == 401
