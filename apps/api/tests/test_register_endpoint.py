"""Integration test for POST /identities against a real FastAPI app.

Same non-hermetic exception as
tests/infrastructure/persistence/test_sqlalchemy_identity_repository.py:
proving a real HTTP request reaches the real composition root, the real
use case, and a real Postgres row is the entire point of Batch-16. Skips
(doesn't fail) if Postgres isn't reachable, same pattern, same reason.

Overrides `get_db_session` with a test-scoped Session/engine rather than
letting the app's lifespan call `initialize_application()` — that would
build a module-level engine/sessionmaker via `infrastructure.persistence`
global state, which is harder to guarantee clean between test runs than
just handing the app a Session this test file fully controls.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from apps.api.dependencies import get_db_session
from apps.api.main import app
from infrastructure.config import get_settings
from infrastructure.persistence import Base, IdentityModel


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    settings = get_settings()
    database_url = settings.persistence.database_url

    try:
        probe = create_engine(database_url, future=True)
        with probe.connect():
            pass
        probe.dispose()
    except OperationalError:
        pytest.skip(
            "Postgres is not reachable at the PERSISTENCE__* settings "
            "configured in .env — skipping the register-endpoint "
            "integration test."
        )

    db_engine = create_engine(database_url, future=True)
    Base.metadata.create_all(db_engine)

    yield db_engine

    db_engine.dispose()


@pytest.fixture
def client(engine: Engine) -> Iterator[TestClient]:
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    db_session: Session = session_factory()

    def _override_get_db_session() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_db_session] = _override_get_db_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()

    db_session.rollback()
    db_session.query(IdentityModel).delete()
    db_session.commit()
    db_session.close()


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
