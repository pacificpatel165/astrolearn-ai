"""Integration test for GET /identities against a real FastAPI app
(Batch-38c). Same non-hermetic, skip-if-Postgres-unreachable pattern as
the other apps/api integration tests; fixtures live in conftest.py.

Admin-only (`require_admin`), same as GET /identities/pending.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


class TestListAllIdentitiesEndpoint:
    def test_returns_200_with_identities_across_every_status(
        self, client: TestClient, admin_token: str
    ) -> None:
        pending_response = client.post(
            "/identities",
            json={
                "email": "still.waiting.overall@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
                "requested_role": "Teacher",
            },
        )
        assert pending_response.status_code == 201
        pending_id = pending_response.json()["id"]

        active_response = client.post(
            "/identities",
            json={
                "email": "already.active.overall@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
            },
        )
        assert active_response.status_code == 201
        active_id = active_response.json()["id"]
        activate_response = client.post(
            f"/identities/{active_id}/activate", headers=_admin_headers(admin_token)
        )
        assert activate_response.status_code == 200

        rejected_response = client.post(
            "/identities",
            json={
                "email": "rejected.overall@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
            },
        )
        assert rejected_response.status_code == 201
        rejected_id = rejected_response.json()["id"]
        deactivate_response = client.post(
            f"/identities/{rejected_id}/deactivate",
            headers=_admin_headers(admin_token),
        )
        assert deactivate_response.status_code == 200

        response = client.get("/identities", headers=_admin_headers(admin_token))

        assert response.status_code == 200
        returned_ids = {entry["id"] for entry in response.json()}
        # Not asserting an exact set — the admin_token fixture itself
        # registers/activates an Admin identity earlier in the same
        # database, so other identities are expected to be present too.
        # What matters here is that every status this test created shows
        # up, unlike GET /identities/pending which would have hidden the
        # active and deactivated ones.
        assert {pending_id, active_id, rejected_id} <= returned_ids

    def test_includes_each_identity_s_status_and_roles(
        self, client: TestClient, admin_token: str
    ) -> None:
        register_response = client.post(
            "/identities",
            json={
                "email": "role.and.status.visibility@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
                "requested_role": "Parent",
            },
        )
        assert register_response.status_code == 201
        identity_id = register_response.json()["id"]

        response = client.get("/identities", headers=_admin_headers(admin_token))

        assert response.status_code == 200
        entry = next(e for e in response.json() if e["id"] == identity_id)
        assert entry["roles"] == ["Parent"]
        assert entry["status"] == "PENDING_VERIFICATION"

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/identities")

        assert response.status_code == 401

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        register_response = client.post(
            "/identities",
            json={
                "email": "non.admin.overall.viewer@example.com",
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
                "email": "non.admin.overall.viewer@example.com",
                "password": _PASSWORD,
            },
        )
        assert login_response.status_code == 200
        student_token = login_response.json()["access_token"]

        response = client.get(
            "/identities",
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403
