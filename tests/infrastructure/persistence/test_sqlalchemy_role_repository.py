"""Integration tests for SqlAlchemyRoleRepository (Batch-39a).

Same non-hermetic, skip-if-Postgres-unreachable pattern as
test_sqlalchemy_identity_repository.py; see that file's own docstring
for the full rationale. Separate `engine`/`session` fixtures here rather
than sharing that module's, since this table (`roles`) is independent of
`identities` and each test file should be runnable on its own.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.identity.src.entities import Role
from domains.identity.src.repositories import RoleRepository
from domains.identity.src.value_objects import Description, RoleId, RoleName
from infrastructure.config import get_settings
from infrastructure.persistence import Base, RoleModel, SqlAlchemyRoleRepository


def _make_role(name: str = "astro.explorer.role") -> Role:
    return Role.create(
        name=RoleName.from_string(name),
        description=Description.from_string(f"{name} role, for tests."),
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
            "configured in .env — skipping SqlAlchemyRoleRepository "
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

    db_session.rollback()
    db_session.query(RoleModel).delete()
    db_session.commit()
    db_session.close()


class TestSatisfiesPort:
    def test_sqlalchemy_role_repository_satisfies_role_repository_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(SqlAlchemyRoleRepository(session), RoleRepository)


class TestSaveAndFindById:
    def test_save_then_find_by_id_round_trips_the_role(self, session: Session) -> None:
        repository = SqlAlchemyRoleRepository(session)
        role = _make_role()

        repository.save(role)
        found = repository.find_by_id(role.id)

        assert found is not None
        assert found.id == role.id
        assert found.name == role.name
        assert found.description == role.description

    def test_find_by_id_returns_none_when_not_found(self, session: Session) -> None:
        repository = SqlAlchemyRoleRepository(session)

        assert repository.find_by_id(RoleId.new()) is None


class TestFindByName:
    def test_find_by_name_returns_the_saved_role(self, session: Session) -> None:
        repository = SqlAlchemyRoleRepository(session)
        role = _make_role(name="astro.stargazer.role")

        repository.save(role)
        found = repository.find_by_name(role.name)

        assert found is not None
        assert found.id == role.id

    def test_find_by_name_returns_none_when_not_found(self, session: Session) -> None:
        repository = SqlAlchemyRoleRepository(session)

        assert repository.find_by_name(RoleName.from_string("Ghost Role")) is None


class TestSaveUpdatesExistingRow:
    def test_saving_a_renamed_role_updates_rather_than_duplicates(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyRoleRepository(session)
        role = _make_role(name="astro.original.role")
        repository.save(role)

        role.rename(RoleName.from_string("astro.renamed.role"))
        repository.save(role)

        found = repository.find_by_id(role.id)
        row_count = session.query(RoleModel).count()

        assert found is not None
        assert found.name.value == "astro.renamed.role"
        assert row_count == 1


class TestFindAll:
    def test_find_all_returns_every_role_ordered_by_name(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyRoleRepository(session)
        repository.save(_make_role(name="zzz.last.role"))
        repository.save(_make_role(name="aaa.first.role"))

        found = repository.find_all()

        assert [role.name.value for role in found] == [
            "aaa.first.role",
            "zzz.last.role",
        ]

    def test_find_all_returns_empty_list_when_nothing_saved(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyRoleRepository(session)

        assert repository.find_all() == []
