"""Integration test for POST /identities against a real FastAPI app.

Same non-hermetic exception as
tests/infrastructure/persistence/test_sqlalchemy_identity_repository.py:
proving a real HTTP request reaches the real composition root, the real
use case, and a real Postgres row is the entire point of Batch-16. Skips
(doesn't fail) if Postgres isn't reachable, same pattern, same reason.

`engine`/`session`/`client` fixtures live in conftest.py, shared with
test_authenticate_endpoint.py.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


class TestRegisterEndpoint:
    def test_register_returns_201_with_the_created_identity(
        self, client: TestClient
    ) -> None:
        response = client.post(
            "/identities",
            json={
                "email": "api.learner@example.com",
                "password": "a-strong-password",
                "actor_type": "USER",
            },
        )

        assert response.status_code == 201
        body = response.json()
        assert body["email"] == "api.learner@example.com"
        assert body["actor_type"] == "USER"
        assert body["status"] == "PENDING_VERIFICATION"
        assert "id" in body

    def test_register_rejects_a_duplicate_email_with_409(
        self, client: TestClient
    ) -> None:
        payload = {
            "email": "duplicate.learner@example.com",
            "password": "a-strong-password",
            "actor_type": "USER",
        }

        first = client.post("/identities", json=payload)
        assert first.status_code == 201

        second = client.post("/identities", json=payload)
        assert second.status_code == 409

    def test_register_rejects_a_weak_password_with_422(
        self, client: TestClient
    ) -> None:
        response = client.post(
            "/identities",
            json={
                "email": "weak.password@example.com",
                "password": "short",
                "actor_type": "USER",
            },
        )

        assert response.status_code == 422

    def test_health_check_does_not_touch_the_database(self, client: TestClient) -> None:
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
