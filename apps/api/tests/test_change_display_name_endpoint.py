"""Integration tests for POST /identities/me/change-display-name and
POST /identities/{identity_id}/change-display-name (Session 3, Batch 16).
Same non-hermetic, skip-if-Postgres-unreachable pattern as the other
apps/api integration tests; fixtures live in conftest.py.

Two endpoints, one use case (`ChangeDisplayName`) — see
apps/api/routers/identity.py's own docstrings on each for how the access
models differ: self-service via bearer token vs. Admin-only via path id.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


def _register_activate_and_login(
    client: TestClient, email: str, admin_token: str
) -> tuple[str, str]:
    """Return (identity_id, bearer_token) for a freshly registered,
    activated identity — same helper shape as test_me_endpoint.py's.
    """
    register_response = client.post(
        "/identities",
        json={
            "email": email,
            "password": _PASSWORD,
            "actor_type": "USER",
            "display_name": "Original Name",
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
    return identity_id, token


class TestChangeMyDisplayNameEndpoint:
    def test_changes_the_callers_own_display_name(
        self, client: TestClient, admin_token: str
    ) -> None:
        _, token = _register_activate_and_login(
            client, "self.rename@example.com", admin_token
        )

        response = client.post(
            "/identities/me/change-display-name",
            json={"display_name": "New Name"},
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        assert response.json()["display_name"] == "New Name"

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post(
            "/identities/me/change-display-name",
            json={"display_name": "New Name"},
        )

        assert response.status_code == 401

    def test_rejects_an_empty_display_name_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        _, token = _register_activate_and_login(
            client, "empty.rename@example.com", admin_token
        )

        response = client.post(
            "/identities/me/change-display-name",
            json={"display_name": ""},
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 422


class TestChangeIdentityDisplayNameEndpoint:
    def test_admin_changes_another_identitys_display_name(
        self, client: TestClient, admin_token: str
    ) -> None:
        identity_id, _ = _register_activate_and_login(
            client, "admin.rename.target@example.com", admin_token
        )

        response = client.post(
            f"/identities/{identity_id}/change-display-name",
            json={"display_name": "Renamed By Admin"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        assert response.json()["display_name"] == "Renamed By Admin"

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        identity_id, token = _register_activate_and_login(
            client, "non.admin.rename.target@example.com", admin_token
        )

        response = client.post(
            f"/identities/{identity_id}/change-display-name",
            json={"display_name": "Attempted Rename"},
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 403

    def test_rejects_an_unknown_id_with_404(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            f"/identities/{uuid4()}/change-display-name",
            json={"display_name": "Doesn't Matter"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 404
