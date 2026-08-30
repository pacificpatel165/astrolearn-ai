"""Integration tests for GET /identities/me and the session-token
mechanics behind it (Batch-23). Same non-hermetic, skip-if-Postgres-
unreachable pattern as the other apps/api integration tests; fixtures
live in conftest.py.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from infrastructure.config import get_settings
from infrastructure.security import JwtTokenService

_PASSWORD = "a-strong-password"


def _register_activate_and_login(
    client: TestClient, email: str, admin_token: str
) -> str:
    """Return a valid bearer token for a freshly registered, activated
    identity.

    Batch-24: activate is now Admin-only, so this needs an admin bearer
    token to perform the activation step.
    """
    register_response = client.post(
        "/identities",
        json={
            "email": email,
            "password": _PASSWORD,
            "actor_type": "USER",
            "display_name": "Test User",
        },
    )
    assert register_response.status_code == 201
    identity_id = register_response.json()["id"]

    activate_response = client.post(
        f"/identities/{identity_id}/activate",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert activate_response.status_code == 200

    login_response = client.post(
        "/identities/authenticate",
        json={"email": email, "password": _PASSWORD},
    )
    assert login_response.status_code == 200
    token: str = login_response.json()["access_token"]
    return token


class TestGetMyIdentityEndpoint:
    def test_returns_200_with_the_callers_own_identity(
        self, client: TestClient, admin_token: str
    ) -> None:
        email = "whoami@example.com"
        token = _register_activate_and_login(client, email, admin_token)

        response = client.get(
            "/identities/me", headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        body = response.json()
        assert body["email"] == email
        # Batch-33b: GET /me now exposes the caller's own roles — a
        # self-registered identity always defaults to "Student" when
        # requested_role is omitted (see RegisterIdentityRequest's own
        # default), so this doubles as regression coverage for that
        # default still landing correctly end to end.
        assert body["roles"] == ["Student"]

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/identities/me")

        assert response.status_code == 401

    def test_rejects_a_malformed_token_with_401(self, client: TestClient) -> None:
        response = client.get(
            "/identities/me",
            headers={"Authorization": "Bearer not-a-real-token"},
        )

        assert response.status_code == 401

    def test_rejects_a_token_signed_with_the_wrong_key_with_401(
        self, client: TestClient, admin_token: str
    ) -> None:
        _register_activate_and_login(client, "wrong.key@example.com", admin_token)

        forged_service = JwtTokenService(
            secret_key="a-completely-different-secret-32-bytes-plus",
            algorithm="HS256",
            expire_minutes=60,
        )
        forged_token = forged_service.issue_token(
            "00000000-0000-0000-0000-000000000000"
        )

        response = client.get(
            "/identities/me",
            headers={"Authorization": f"Bearer {forged_token}"},
        )

        assert response.status_code == 401

    def test_rejects_a_token_for_an_identity_that_no_longer_exists_with_401(
        self, client: TestClient
    ) -> None:
        # A well-formed, correctly-signed token naming an id that was
        # never actually registered — proves get_current_identity checks
        # the repository, not just the signature.
        settings = get_settings().auth
        token_service = JwtTokenService(
            secret_key=settings.secret_key,
            algorithm=settings.algorithm,
            expire_minutes=settings.access_token_expire_minutes,
        )
        token = token_service.issue_token("11111111-1111-1111-1111-111111111111")

        response = client.get(
            "/identities/me", headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 401
