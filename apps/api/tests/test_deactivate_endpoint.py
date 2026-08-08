"""Integration test for POST /identities/{id}/deactivate against a real
FastAPI app. Same non-hermetic, skip-if-Postgres-unreachable pattern as
the other apps/api integration tests; fixtures live in conftest.py.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


class TestDeactivateEndpoint:
    def test_deactivate_returns_200_with_the_deactivated_identity(
        self, client: TestClient
    ) -> None:
        register_response = client.post(
            "/identities",
            json={
                "email": "to.deactivate@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
            },
        )
        assert register_response.status_code == 201
        identity_id = register_response.json()["id"]

        response = client.post(f"/identities/{identity_id}/deactivate")

        assert response.status_code == 200
        assert response.json()["status"] == "DEACTIVATED"

    def test_deactivate_works_from_pending_without_activating_first(
        self, client: TestClient
    ) -> None:
        # Identity.deactivate() has no "must currently be Active"
        # precondition, unlike activate()/lock() — this is the HTTP-level
        # proof of that deliberate difference (see DeactivateIdentity's
        # own docstring).
        register_response = client.post(
            "/identities",
            json={
                "email": "pending.to.deactivate@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
            },
        )
        assert register_response.status_code == 201
        assert register_response.json()["status"] == "PENDING_VERIFICATION"
        identity_id = register_response.json()["id"]

        response = client.post(f"/identities/{identity_id}/deactivate")

        assert response.status_code == 200
        assert response.json()["status"] == "DEACTIVATED"

    def test_deactivate_rejects_an_unknown_id_with_404(
        self, client: TestClient
    ) -> None:
        response = client.post(f"/identities/{uuid4()}/deactivate")

        assert response.status_code == 404

    def test_deactivate_rejects_a_malformed_id_with_422(
        self, client: TestClient
    ) -> None:
        response = client.post("/identities/not-a-uuid/deactivate")

        assert response.status_code == 422
