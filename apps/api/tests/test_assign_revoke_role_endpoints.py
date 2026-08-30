"""Integration tests for POST /identities/{id}/assign-role and
POST /identities/{id}/revoke-role against a real FastAPI app (Batch-39b).
Same non-hermetic, skip-if-Postgres-unreachable pattern as the other
apps/api integration tests; fixtures live in conftest.py.

No "create role" endpoint exists yet (that's real future work, not part
of this batch) — catalog roles are seeded directly through
`SqlAlchemyRoleRepository`, the same pattern `admin_token` itself already
uses to seed an Admin identity directly through the domain layer rather
than through an endpoint that can't grant it.
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from domains.identity.src.entities.role import Role
from domains.identity.src.value_objects import Description, RoleName
from infrastructure.persistence import SqlAlchemyRoleRepository

_PASSWORD = "a-strong-password"


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


def _seed_role(session: Session, name: str) -> Role:
    role = Role.create(
        name=RoleName.from_string(name),
        description=Description.from_string(f"{name} role, seeded for a test."),
    )
    SqlAlchemyRoleRepository(session).save(role)
    return role


class TestAssignRoleEndpoint:
    def test_assigns_a_catalog_role_and_returns_200(
        self, client: TestClient, session: Session, admin_token: str
    ) -> None:
        _seed_role(session, "Teacher")
        register_response = client.post(
            "/identities",
            json={
                "email": "role.recipient@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
            },
        )
        assert register_response.status_code == 201
        identity_id = register_response.json()["id"]

        response = client.post(
            f"/identities/{identity_id}/assign-role",
            json={"role_name": "Teacher"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200
        assert "Teacher" in response.json()["roles"]

    def test_returns_404_when_role_not_in_catalog(
        self, client: TestClient, admin_token: str
    ) -> None:
        register_response = client.post(
            "/identities",
            json={
                "email": "no.such.role@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
            },
        )
        assert register_response.status_code == 201
        identity_id = register_response.json()["id"]

        response = client.post(
            f"/identities/{identity_id}/assign-role",
            json={"role_name": "Ghost Role"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 404

    def test_returns_404_when_identity_does_not_exist(
        self, client: TestClient, session: Session, admin_token: str
    ) -> None:
        _seed_role(session, "Teacher")

        response = client.post(
            "/identities/00000000-0000-0000-0000-000000000000/assign-role",
            json={"role_name": "Teacher"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 404

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post(
            "/identities/00000000-0000-0000-0000-000000000000/assign-role",
            json={"role_name": "Teacher"},
        )

        assert response.status_code == 401

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, session: Session, admin_token: str
    ) -> None:
        _seed_role(session, "Teacher")
        register_response = client.post(
            "/identities",
            json={
                "email": "non.admin.assigner@example.com",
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
            json={"email": "non.admin.assigner@example.com", "password": _PASSWORD},
        )
        assert login_response.status_code == 200
        student_token = login_response.json()["access_token"]

        response = client.post(
            f"/identities/{student_id}/assign-role",
            json={"role_name": "Teacher"},
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403


class TestRevokeRoleEndpoint:
    def test_revokes_a_held_role_and_returns_200(
        self, client: TestClient, session: Session, admin_token: str
    ) -> None:
        _seed_role(session, "Teacher")
        register_response = client.post(
            "/identities",
            json={
                "email": "role.holder@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
            },
        )
        assert register_response.status_code == 201
        identity_id = register_response.json()["id"]
        assign_response = client.post(
            f"/identities/{identity_id}/assign-role",
            json={"role_name": "Teacher"},
            headers=_admin_headers(admin_token),
        )
        assert assign_response.status_code == 200

        response = client.post(
            f"/identities/{identity_id}/revoke-role",
            json={"role_name": "Teacher"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200
        assert "Teacher" not in response.json()["roles"]

    def test_returns_409_when_revoking_the_last_role(
        self, client: TestClient, session: Session, admin_token: str
    ) -> None:
        # Batch-39c note: registration now looks up this exact seeded
        # catalog row by name (find-or-create) instead of building its
        # own throwaway Role, so this identity's "Student" role really
        # is this catalog row — the Batch-39b limitation this test used
        # to document (a silent 200 no-op here) is resolved as of 39c.
        _seed_role(session, "Student")
        register_response = client.post(
            "/identities",
            json={
                "email": "only.one.role@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
                "requested_role": "Student",
            },
        )
        assert register_response.status_code == 201
        identity_id = register_response.json()["id"]

        response = client.post(
            f"/identities/{identity_id}/revoke-role",
            json={"role_name": "Student"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 409

    def test_returns_404_when_role_not_in_catalog(
        self, client: TestClient, admin_token: str
    ) -> None:
        register_response = client.post(
            "/identities",
            json={
                "email": "revoke.no.such.role@example.com",
                "password": _PASSWORD,
                "actor_type": "USER",
                "display_name": "Test User",
            },
        )
        assert register_response.status_code == 201
        identity_id = register_response.json()["id"]

        response = client.post(
            f"/identities/{identity_id}/revoke-role",
            json={"role_name": "Ghost Role"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 404

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, session: Session, admin_token: str
    ) -> None:
        _seed_role(session, "Teacher")
        register_response = client.post(
            "/identities",
            json={
                "email": "non.admin.revoker@example.com",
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
            json={"email": "non.admin.revoker@example.com", "password": _PASSWORD},
        )
        assert login_response.status_code == 200
        student_token = login_response.json()["access_token"]

        response = client.post(
            f"/identities/{student_id}/revoke-role",
            json={"role_name": "Teacher"},
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403
