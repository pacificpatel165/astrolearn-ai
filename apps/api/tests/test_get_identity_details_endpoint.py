"""Integration test for GET /identities/{id} against a real FastAPI app.
Same non-hermetic, skip-if-Postgres-unreachable pattern as the other
apps/api integration tests; fixtures live in conftest.py.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


class TestGetIdentityDetailsEndpoint:
    def test_get_returns_200_with_the_identity(self, client: TestClient) -> None:
        register_response = client.post(
            "/identities",
            json={
                "email": "details.lookup@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
            },
        )
        assert register_response.status_code == 201
        identity_id = register_response.json()["id"]

        response = client.get(f"/identities/{identity_id}")

        assert response.status_code == 200
        body = response.json()
        assert body["id"] == identity_id
        assert body["email"] == "details.lookup@example.com"
        assert body["status"] == "PENDING_VERIFICATION"

    def test_get_rejects_an_unknown_id_with_404(self, client: TestClient) -> None:
        response = client.get(f"/identities/{uuid4()}")

        assert response.status_code == 404

    def test_get_rejects_a_malformed_id_with_422(self, client: TestClient) -> None:
        response = client.get("/identities/not-a-uuid")

        assert response.status_code == 422
