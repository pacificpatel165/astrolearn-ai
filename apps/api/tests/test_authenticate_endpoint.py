"""Integration test for POST /identities/authenticate against a real
FastAPI app. Same non-hermetic, skip-if-Postgres-unreachable pattern as
test_register_endpoint.py; `engine`/`session`/`client` fixtures live in
conftest.py.

AuthenticateIdentity requires an Active identity (Identity.record_login()
refuses anything else), but Activate Identity has no HTTP endpoint yet
(that's a later batch). So each test that needs a successful login
registers via the real HTTP endpoint, then activates the resulting row
directly through the domain/repository layer using the same `session`
the test's `client` is wired to — going around the HTTP layer only for
setup a real endpoint can't yet provide, not as a shortcut around what's
actually being tested.
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from domains.identity.src.value_objects import IdentityId
from infrastructure.persistence import SqlAlchemyIdentityRepository

_PASSWORD = "a-strong-password"


def _register_and_activate(client: TestClient, session: Session, email: str) -> None:
    response = client.post(
        "/identities",
        json={"email": email, "password": _PASSWORD, "actor_type": "USER"},
    )
    assert response.status_code == 201
    identity_id = response.json()["id"]

    repository = SqlAlchemyIdentityRepository(session)
    identity = repository.find_by_id(IdentityId.from_string(identity_id))
    assert identity is not None

    identity.activate()
    repository.save(identity)


class TestAuthenticateEndpoint:
    def test_authenticate_returns_200_with_the_identity(
        self, client: TestClient, session: Session
    ) -> None:
        email = "active.learner@example.com"
        _register_and_activate(client, session, email)

        response = client.post(
            "/identities/authenticate",
            json={"email": email, "password": _PASSWORD},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["email"] == email
        assert body["status"] == "ACTIVE"

    def test_authenticate_rejects_wrong_password_with_401(
        self, client: TestClient, session: Session
    ) -> None:
        email = "wrong.password@example.com"
        _register_and_activate(client, session, email)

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
            json={"email": email, "password": _PASSWORD, "actor_type": "USER"},
        )
        assert register_response.status_code == 201
        assert register_response.json()["status"] == "PENDING_VERIFICATION"

        response = client.post(
            "/identities/authenticate",
            json={"email": email, "password": _PASSWORD},
        )

        assert response.status_code == 409
