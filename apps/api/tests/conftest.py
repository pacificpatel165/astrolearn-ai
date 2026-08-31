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
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities.role import Role
from domains.identity.src.value_objects import ActorType, Description, Email, RoleName
from infrastructure.config import get_settings
from infrastructure.persistence import (
    ApodCacheModel,
    Base,
    ChunkModel,
    ConversationModel,
    DocumentModel,
    FactModel,
    FlashcardModel,
    IdentityModel,
    MessageModel,
    QuizAttemptModel,
    QuizModel,
    RoleModel,
    SqlAlchemyIdentityRepository,
)
from infrastructure.security import BcryptPasswordHasher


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
    # Batch-39b: roles now persist too (Batch-39a's `roles` table) — a
    # test that seeds a catalog role (e.g. via SqlAlchemyRoleRepository
    # directly, the same pattern `admin_token` already uses for
    # identities) would otherwise leak into the next test and trip the
    # `name` column's unique constraint.
    db_session.query(RoleModel).delete()
    # Knowledge Batch-03: facts now persist too (Batch-02's `facts`
    # table) — same leak-into-the-next-test risk as roles above.
    db_session.query(FactModel).delete()
    # Assessment Batch-03: quizzes/flashcards now reachable over HTTP too
    # (Batch-02's `quizzes`/`flashcards` tables) — same leak risk.
    db_session.query(QuizModel).delete()
    db_session.query(FlashcardModel).delete()
    # Analytics Batch B: quiz_attempts now reachable over HTTP too — same
    # leak-into-the-next-test risk as every other table above.
    db_session.query(QuizAttemptModel).delete()
    # Knowledge Batch-03: documents/chunks now reachable over HTTP too —
    # same leak risk. Chunks first, same FK-ordering reasoning
    # test_sqlalchemy_chunk_repository.py's own teardown already
    # follows (chunks.document_id -> documents.id).
    db_session.query(ChunkModel).delete()
    db_session.query(DocumentModel).delete()
    # Conversation Batch 07: messages/conversations now reachable over
    # HTTP too — same leak risk. Messages first, same FK-ordering
    # reasoning as chunks/documents above (messages.conversation_id ->
    # conversations.id).
    db_session.query(MessageModel).delete()
    db_session.query(ConversationModel).delete()
    # Integration Batch 19: apod_cache now reachable over HTTP too — same
    # leak-into-the-next-test risk as every other table above. Matters
    # more than most: the table's business key is `entry_date`, i.e.
    # "today," so a row left over from an earlier test would silently
    # look like a legitimate cache hit to the very next test that calls
    # GET /integration/apod, not just an unrelated leftover row.
    db_session.query(ApodCacheModel).delete()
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


_ADMIN_PASSWORD = "an-admin-test-password-well-over-thirty-two-bytes"


@pytest.fixture
def admin_token(session: Session, client: TestClient) -> str:
    """A real bearer token for a real Active Admin identity.

    Batch-24: every test that exercises a `require_admin`-gated endpoint
    needs one of these. The Admin identity is created the same way
    `scripts/seed_admin.py` creates the real one — directly through the
    domain layer (`Identity.create()` + `.activate()`), never through
    POST /identities, since self-registration can never grant "Admin"
    (RegisterIdentity.SELF_SERVE_ROLES, Batch-23b). Once the identity
    exists, this logs in through the real POST /identities/authenticate
    endpoint, the same way a real Admin would, rather than minting a
    token directly with JwtTokenService — that way this fixture also
    doubles as a check that the seeded identity can actually log in.
    """
    repository = SqlAlchemyIdentityRepository(session)
    password_hasher = BcryptPasswordHasher()

    admin_role = Role.create(
        name=RoleName.from_string("Admin"),
        description=Description.from_string("Full administrative access."),
    )
    identity = Identity.create(
        email=Email.from_string("admin.fixture@example.com"),
        actor_type=ActorType.USER,
        password_hash=password_hasher.hash(_ADMIN_PASSWORD),
        roles={admin_role},
    )
    identity.activate()
    repository.save(identity)

    response = client.post(
        "/identities/authenticate",
        json={"email": "admin.fixture@example.com", "password": _ADMIN_PASSWORD},
    )
    assert response.status_code == 200, response.text

    return response.json()["access_token"]
