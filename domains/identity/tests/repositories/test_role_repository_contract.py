"""Contract tests for the RoleRepository port (Batch-39a).

Same convention `test_identity_repository_contract.py` established:
written against the port's contract, exercising InMemoryRoleRepository,
so the same assertions apply to SqlAlchemyRoleRepository too (see
tests/infrastructure/persistence/test_sqlalchemy_role_repository.py).
"""

from __future__ import annotations

from domains.identity.src.entities import Role
from domains.identity.src.repositories import RoleRepository
from domains.identity.src.value_objects import Description, RoleId, RoleName

from .in_memory_role_repository import InMemoryRoleRepository


def _make_role(name: str = "Student") -> Role:
    return Role.create(
        name=RoleName.from_string(name),
        description=Description.from_string(f"{name} role."),
    )


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_role_repository_protocol(self) -> None:
        repository = InMemoryRoleRepository()

        assert isinstance(repository, RoleRepository)


class TestSaveAndFindById:
    def test_save_then_find_by_id_returns_the_role(self) -> None:
        repository = InMemoryRoleRepository()
        role = _make_role()

        repository.save(role)

        assert repository.find_by_id(role.id) == role

    def test_find_by_id_returns_none_when_not_saved(self) -> None:
        repository = InMemoryRoleRepository()

        assert repository.find_by_id(RoleId.new()) is None

    def test_save_again_overwrites_the_previous_version(self) -> None:
        repository = InMemoryRoleRepository()
        role = _make_role()
        repository.save(role)

        role.rename(RoleName.from_string("Renamed Student"))
        repository.save(role)

        found = repository.find_by_id(role.id)
        assert found is not None
        assert found.name.value == "Renamed Student"


class TestFindByName:
    def test_find_by_name_returns_the_role(self) -> None:
        repository = InMemoryRoleRepository()
        role = _make_role("Teacher")
        repository.save(role)

        found = repository.find_by_name(RoleName.from_string("Teacher"))

        assert found == role

    def test_find_by_name_returns_none_when_not_saved(self) -> None:
        repository = InMemoryRoleRepository()

        assert repository.find_by_name(RoleName.from_string("Ghost")) is None

    def test_find_by_name_returns_none_for_a_different_name(self) -> None:
        repository = InMemoryRoleRepository()
        repository.save(_make_role("Student"))

        assert repository.find_by_name(RoleName.from_string("Admin")) is None


class TestFindAll:
    def test_find_all_returns_every_role(self) -> None:
        repository = InMemoryRoleRepository()
        student = _make_role("Student")
        teacher = _make_role("Teacher")
        repository.save(student)
        repository.save(teacher)

        found = repository.find_all()

        assert {role.id for role in found} == {student.id, teacher.id}

    def test_find_all_returns_empty_list_when_nothing_saved(self) -> None:
        repository = InMemoryRoleRepository()

        assert repository.find_all() == []
