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
                "display_name": "Api Learner",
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
            "display_name": "Duplicate Learner",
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
                "display_name": "Weak Password",
            },
        )

        assert response.status_code == 422

    def test_health_check_does_not_touch_the_database(self, client: TestClient) -> None:
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestRequestedRole:
    """Batch-23b: self-serve role selection.

    Batch-33b added `roles` to IdentityResponseSchema (previously a known
    gap here — this class used to only confirm accept/reject at the HTTP
    boundary, not that the specific requested role landed on the
    identity), so `test_accepts_parent_and_teacher` below now also checks
    the response body directly, not just the status code. Domain-level
    coverage for the same behavior still lives separately in
    apps/identity/tests/test_register_identity.py.
    """

    def test_omitting_requested_role_still_succeeds(self, client: TestClient) -> None:
        response = client.post(
            "/identities",
            json={
                "email": "default.role@example.com",
                "password": "a-strong-password",
                "actor_type": "USER",
                "display_name": "Default Role",
            },
        )

        assert response.status_code == 201

    def test_accepts_parent_and_teacher(self, client: TestClient) -> None:
        for role, email in [
            ("Parent", "parent.role@example.com"),
            ("Teacher", "teacher.role@example.com"),
        ]:
            response = client.post(
                "/identities",
                json={
                    "email": email,
                    "password": "a-strong-password",
                    "actor_type": "USER",
                    "display_name": "Role Tester",
                    "requested_role": role,
                },
            )

            assert response.status_code == 201, role
            assert response.json()["roles"] == [role]

    def test_rejects_admin_with_422(self, client: TestClient) -> None:
        response = client.post(
            "/identities",
            json={
                "email": "aspiring.admin@example.com",
                "password": "a-strong-password",
                "actor_type": "USER",
                "display_name": "Aspiring Admin",
                "requested_role": "Admin",
            },
        )

        assert response.status_code == 422

    def test_rejects_an_unrecognized_role_with_422(self, client: TestClient) -> None:
        response = client.post(
            "/identities",
            json={
                "email": "nonsense.role@example.com",
                "password": "a-strong-password",
                "actor_type": "USER",
                "display_name": "Nonsense Role",
                "requested_role": "Astronaut",
            },
        )

        assert response.status_code == 422
