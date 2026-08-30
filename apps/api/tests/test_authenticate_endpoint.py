"""Integration test for POST /identities/authenticate against a real
FastAPI app. Same non-hermetic, skip-if-Postgres-unreachable pattern as
test_register_endpoint.py; `engine`/`session`/`client` fixtures live in
conftest.py.

AuthenticateIdentity requires an Active identity (Identity.record_login()
refuses anything else). Batch-17 originally had to activate the
registered row directly through the repository, since Activate had no
HTTP endpoint yet. Batch-19 added POST /identities/{id}/activate, so this
now goes through the real endpoint end to end — no more reaching around
the HTTP layer for setup. Batch-24 made activate Admin-only, so
`_register_and_activate` now needs an admin bearer token to do that.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


def _register_and_activate(client: TestClient, email: str, admin_token: str) -> None:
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
    assert activate_response.json()["status"] == "ACTIVE"


class TestAuthenticateEndpoint:
    def test_authenticate_returns_200_with_a_token_and_the_identity(
        self, client: TestClient, admin_token: str
    ) -> None:
        email = "active.learner@example.com"
        _register_and_activate(client, email, admin_token)

        response = client.post(
            "/identities/authenticate",
            json={"email": email, "password": _PASSWORD},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["token_type"] == "bearer"
        assert isinstance(body["access_token"], str) and body["access_token"]
        assert body["identity"]["email"] == email
        assert body["identity"]["status"] == "ACTIVE"

    def test_authenticate_returns_a_token_that_get_my_identity_accepts(
        self, client: TestClient, admin_token: str
    ) -> None:
        email = "token.round.trip@example.com"
        _register_and_activate(client, email, admin_token)

        login_response = client.post(
            "/identities/authenticate",
            json={"email": email, "password": _PASSWORD},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        me_response = client.get(
            "/identities/me", headers={"Authorization": f"Bearer {token}"}
        )

        assert me_response.status_code == 200
        assert me_response.json()["email"] == email

    def test_authenticate_rejects_wrong_password_with_401(
        self, client: TestClient, admin_token: str
    ) -> None:
        email = "wrong.password@example.com"
        _register_and_activate(client, email, admin_token)

        response = client.post(
            "/identities/authenticate",
            json={"email": email, "password": "not-the-right-password"},
        )

        assert response.status_code == 401

    def test_authenticate_rejects_unknown_email_with_401(
        self, client: TestClient
    ) -> None:
        response = client.post(
            "/identities/authenticate",
            json={"email": "nobody.registered@example.com", "password": "whatever"},
        )

        assert response.status_code == 401

    def test_authenticate_rejects_a_not_yet_active_identity_with_409(
        self, client: TestClient
    ) -> None:
        email = "pending.learner@example.com"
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
        assert register_response.json()["status"] == "PENDING_VERIFICATION"

        response = client.post(
            "/identities/authenticate",
            json={"email": email, "password": _PASSWORD},
        )

        assert response.status_code == 409
        # Batch-36: pending specifically, not the old generic "must be
        # active" message — see Identity.record_login()'s own docstring.
        assert "awaiting admin approval" in response.json()["detail"]
