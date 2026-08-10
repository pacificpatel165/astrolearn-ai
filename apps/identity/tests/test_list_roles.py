"""End-to-end test for the ListRoles use case (Batch-39d)."""

from __future__ import annotations

import pytest

from apps.identity.use_cases import ListRoles
from domains.identity.src.entities import Role
from domains.identity.src.value_objects import Description, RoleName
from domains.identity.tests.repositories.in_memory_role_repository import (
    InMemoryRoleRepository,
)


@pytest.fixture
def repository() -> InMemoryRoleRepository:
    return InMemoryRoleRepository()


@pytest.fixture
def list_roles(repository: InMemoryRoleRepository) -> ListRoles:
    return ListRoles(repository=repository)


def _make_role(name: str) -> Role:
    return Role.create(
        name=RoleName.from_string(name),
        description=Description.from_string(f"{name} role."),
    )


class TestListRoles:
    def test_returns_every_role_in_the_catalog(self, list_roles, repository) -> None:
        student = _make_role("Student")
        teacher = _make_role("Teacher")
        repository.save(student)
        repository.save(teacher)

        result = list_roles.execute()

        assert {role.id for role in result.roles} == {student.id, teacher.id}

    def test_returns_empty_list_when_catalog_is_empty(self, list_roles) -> None:
        result = list_roles.execute()

        assert result.roles == []
