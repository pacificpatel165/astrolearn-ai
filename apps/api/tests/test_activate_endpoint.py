"""Integration test for POST /identities/{id}/activate against a real
FastAPI app. Same non-hermetic, skip-if-Postgres-unreachable pattern as
the other apps/api integration tests; `engine`/`session`/`client`
fixtures live in conftest.py.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


class TestActivateEndpoint:
    def test_activate_returns_200_with_the_activated_identity(
        self, client: TestClient
    ) -> None:
        register_response = client.post(
            "/identities",
            json={
                "email": "to.activate@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
            },
        )
        assert register_response.status_code == 201
        identity_id = register_response.json()["id"]

        response = client.post(f"/identities/{identity_id}/activate")

        assert response.status_code == 200
        assert response.json()["status"] == "ACTIVE"

    def test_activate_rejects_an_unknown_id_with_404(self, client: TestClient) -> None:
        response = client.post(f"/identities/{uuid4()}/activate")

        assert response.status_code == 404

    def test_activate_rejects_a_malformed_id_with_422(self, client: TestClient) -> None:
        response = client.post("/identities/not-a-uuid/activate")

        assert response.status_code == 422
