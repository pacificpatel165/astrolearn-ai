"""Integration test for GET /roles against a real FastAPI app (Batch-39d).
Same non-hermetic, skip-if-Postgres-unreachable pattern as the other
apps/api integration tests; fixtures live in conftest.py.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


class TestListRolesEndpoint:
    def test_returns_200_with_roles_seeded_by_registration(
        self, client: TestClient, admin_token: str
    ) -> None:
        # No "create role" endpoint exists (Batch-39d note) — registering
        # is what seeds the catalog, per Batch-39c's find-or-create.
        register_response = client.post(
            "/identities",
            json={
                "email": "catalog.seed@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
                "requested_role": "Teacher",
            },
        )
        assert register_response.status_code == 201

        response = client.get("/roles", headers=_admin_headers(admin_token))

        assert response.status_code == 200
        names = {entry["name"] for entry in response.json()}
        assert "Teacher" in names

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/roles")

        assert response.status_code == 401

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        register_response = client.post(
            "/identities",
            json={
                "email": "non.admin.role.viewer@example.com",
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
            json={
                "email": "non.admin.role.viewer@example.com",
                "password": _PASSWORD,
            },
        )
        assert login_response.status_code == 200
        student_token = login_response.json()["access_token"]

        response = client.get(
            "/roles", headers={"Authorization": f"Bearer {student_token}"}
        )

        assert response.status_code == 403
