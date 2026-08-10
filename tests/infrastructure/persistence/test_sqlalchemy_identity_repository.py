"""Integration tests for SqlAlchemyIdentityRepository.

These tests hit a real Postgres database via the project's real
`infrastructure.config`/`infrastructure.persistence` settings — the one
test file in the suite that isn't hermetic, deliberately: proving the
mapping between the Identity aggregate and its ORM row survives a real
round trip through Postgres is the entire point of Batch-09. Postgres
availability wasn't confirmed when this batch started (see
`MASTER_PROGRESS.md`), so every test in this module is *skipped*, not
failed, if the database configured by `PERSISTENCE__*` in `.env` isn't
reachable.

**Batch-18 note:** the `engine` fixture below still builds its own schema
via `Base.metadata.create_all()` rather than running Alembic migrations —
same reasoning as `apps/api/tests/conftest.py`: Alembic
(`alembic/versions/`) governs real schema evolution, tests build a
throwaway schema straight from current ORM metadata for speed and
independence from migration state.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.identity.src.aggregates.identity import Identity
from domains.identity.src.entities.role import Role
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    Email,
    IdentityStatus,
    LockMetadata,
    LockReason,
    PasswordHash,
    RoleName,
)
from infrastructure.config import get_settings
from infrastructure.persistence import Base, IdentityModel, SqlAlchemyIdentityRepository


def _make_identity(email: str = "astro.learner@example.com") -> Identity:
    role = Role.create(
        name=RoleName.from_string("Student"),
        description=Description.from_string("Default role assigned on registration."),
    )
    return Identity.create(
        email=Email.from_string(email),
        actor_type=ActorType.USER,
        password_hash=PasswordHash.from_string("fake-hash:irrelevant-for-this-test"),
        roles={role},
    )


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
            "configured in .env — skipping SqlAlchemyIdentityRepository "
            "integration tests."
        )

    db_engine = create_engine(database_url, future=True)
    Base.metadata.create_all(db_engine)

    yield db_engine

    db_engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    db_session = session_factory()

    yield db_session

    # Every test starts from an empty table — simpler than per-test
    # rollback, since save() commits internally and there's nothing else
    # sharing this table yet.
    db_session.rollback()
    db_session.query(IdentityModel).delete()
    db_session.commit()
    db_session.close()


class TestSatisfiesPort:
    def test_sqlalchemy_identity_repository_satisfies_identity_repository_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(SqlAlchemyIdentityRepository(session), IdentityRepository)


class TestSaveAndFindById:
    def test_save_then_find_by_id_round_trips_the_identity(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyIdentityRepository(session)
        identity = _make_identity()

        repository.save(identity)
        found = repository.find_by_id(identity.id)

        assert found is not None
        assert found.id == identity.id
        assert found.email == identity.email
        assert found.actor_type == identity.actor_type
        assert found.password_hash == identity.password_hash
        assert found.status == identity.status
        assert {role.name.value for role in found.roles} == {"Student"}

    def test_find_by_id_returns_none_when_not_found(self, session: Session) -> None:
        repository = SqlAlchemyIdentityRepository(session)
        identity = _make_identity()

        assert repository.find_by_id(identity.id) is None


class TestFindByEmail:
    def test_find_by_email_returns_the_saved_identity(self, session: Session) -> None:
        repository = SqlAlchemyIdentityRepository(session)
        identity = _make_identity(email="rocket.scientist@example.com")

        repository.save(identity)
        found = repository.find_by_email(identity.email)

        assert found is not None
        assert found.id == identity.id

    def test_find_by_email_returns_none_when_not_found(self, session: Session) -> None:
        repository = SqlAlchemyIdentityRepository(session)

        assert repository.find_by_email(Email.from_string("nobody@example.com")) is None


class TestSaveUpdatesExistingRow:
    def test_saving_a_modified_identity_updates_rather_than_duplicates(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyIdentityRepository(session)
        identity = _make_identity()
        repository.save(identity)

        identity.activate()
        repository.save(identity)

        found = repository.find_by_id(identity.id)
        row_count = session.query(IdentityModel).count()

        assert found is not None
        assert found.status == identity.status
        assert found.version == identity.version
        assert row_count == 1


class TestFindByStatus:
    def test_find_by_status_returns_only_matching_identities(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyIdentityRepository(session)
        pending = _make_identity(email="still.pending@example.com")
        active = _make_identity(email="already.active@example.com")
        active.activate()
        repository.save(pending)
        repository.save(active)

        found = repository.find_by_status(IdentityStatus.PENDING_VERIFICATION)

        assert [identity.id for identity in found] == [pending.id]

    def test_find_by_status_returns_empty_list_when_nothing_matches(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyIdentityRepository(session)

        assert repository.find_by_status(IdentityStatus.PENDING_VERIFICATION) == []

    def test_find_by_status_orders_oldest_created_at_first(
        self, session: Session
    ) -> None:
        # Both identities are PENDING_VERIFICATION by default (Identity.create()).
        # Saved in reverse chronological order on purpose, to prove the
        # ORDER BY created_at ASC clause — not insertion order — decides
        # the result order.
        repository = SqlAlchemyIdentityRepository(session)
        first_registered = _make_identity(email="first.in.line@example.com")
        second_registered = _make_identity(email="second.in.line@example.com")
        repository.save(second_registered)
        repository.save(first_registered)

        found = repository.find_by_status(IdentityStatus.PENDING_VERIFICATION)

        assert [identity.id for identity in found] == [
            min(first_registered, second_registered, key=lambda i: i.created_at).id,
            max(first_registered, second_registered, key=lambda i: i.created_at).id,
        ]


class TestFindAll:
    """Batch-38c."""

    def test_find_all_returns_every_identity_regardless_of_status(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyIdentityRepository(session)
        pending = _make_identity(email="still.pending.overall@example.com")
        active = _make_identity(email="already.active.overall@example.com")
        active.activate()
        repository.save(pending)
        repository.save(active)

        found = repository.find_all()

        assert {identity.id for identity in found} == {pending.id, active.id}

    def test_find_all_returns_empty_list_when_nothing_saved(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyIdentityRepository(session)

        assert repository.find_all() == []

    def test_find_all_orders_oldest_created_at_first(self, session: Session) -> None:
        repository = SqlAlchemyIdentityRepository(session)
        first_registered = _make_identity(email="first.overall@example.com")
        second_registered = _make_identity(email="second.overall@example.com")
        repository.save(second_registered)
        repository.save(first_registered)

        found = repository.find_all()

        assert [identity.id for identity in found] == [
            min(first_registered, second_registered, key=lambda i: i.created_at).id,
            max(first_registered, second_registered, key=lambda i: i.created_at).id,
        ]


class TestLockMetadataRoundTrips:
    def test_locked_identity_round_trips_its_lock_metadata(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyIdentityRepository(session)
        identity = _make_identity()
        identity.activate()

        metadata = LockMetadata(
            reason=LockReason.ADMIN_SECURITY_ACTION,
            locked_at=datetime.now(UTC),
            locked_by="admin@example.com",
        )
        identity.lock(metadata)
        repository.save(identity)

        found = repository.find_by_id(identity.id)

        assert found is not None
        assert found.lock_metadata is not None
        assert found.lock_metadata.reason == metadata.reason
        assert found.lock_metadata.locked_by == metadata.locked_by
