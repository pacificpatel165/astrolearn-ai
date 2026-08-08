"""Shared fixtures for apps/api's integration tests.

Extracted out of test_register_endpoint.py once a second endpoint test
module needed the exact same real-Postgres-backed TestClient setup —
one `engine`/`client` fixture pair, not copy-pasted per test file.

**Batch-18 note:** this still calls `Base.metadata.create_all()`
directly, on purpose, rather than running Alembic migrations before each
test session. Alembic (alembic/versions/) is the source of truth for
*real* dev/local-run schema evolution; tests build their own throwaway
schema straight from the current ORM metadata because that's faster and
because a test run failing due to an out-of-date migration would be
confusing a hermetic-enough test suite shouldn't have to reason about.
The two are expected to describe the same schema — if they ever drift,
that's a sign a migration is missing, not that this fixture is wrong.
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
            "configured in .env — skipping apps/api integration tests."
        )

    db_engine = create_engine(database_url, future=True)
    Base.metadata.create_all(db_engine)

    yield db_engine

    db_engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """The real Session backing a test's TestClient calls — exposed
    separately from `client` so a test can also set up state directly
    against the domain/repository layer (e.g. activating an identity)
    before exercising an HTTP endpoint that requires that state, without
    going through an endpoint that doesn't exist yet.
    """
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    db_session: Session = session_factory()

    yield db_session

    db_session.rollback()
    db_session.query(IdentityModel).delete()
    db_session.commit()
    db_session.close()


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    def _override_get_db_session() -> Iterator[Session]:
        yield session

    app.dependency_overrides[get_db_session] = _override_get_db_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
