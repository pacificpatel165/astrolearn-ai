"""End-to-end test for the AssignRole use case (Batch-39b)."""

from __future__ import annotations

import pytest

from apps.identity.use_cases import AssignRole, AssignRoleRequest
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.exceptions import IdentityNotFoundError, RoleNotFoundError
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    Email,
    IdentityId,
    RoleName,
)
from domains.identity.tests.repositories.fake_password_hasher import (
    FakePasswordHasher,
)
from domains.identity.tests.repositories.in_memory_identity_repository import (
    InMemoryIdentityRepository,
)
from domains.identity.tests.repositories.in_memory_role_repository import (
    InMemoryRoleRepository,
)


@pytest.fixture
def identity_repository() -> InMemoryIdentityRepository:
    return InMemoryIdentityRepository()


@pytest.fixture
def role_repository() -> InMemoryRoleRepository:
    return InMemoryRoleRepository()


@pytest.fixture
def assign_role(
    identity_repository: InMemoryIdentityRepository,
    role_repository: InMemoryRoleRepository,
) -> AssignRole:
    return AssignRole(
        identity_repository=identity_repository, role_repository=role_repository
    )


def _make_identity(email: str = "student@example.com") -> Identity:
    role = Role.create(
        name=RoleName.from_string("Student"),
        description=Description.from_string("Default role."),
    )
    identity = Identity.create(
        email=Email.from_string(email),
        actor_type=ActorType.USER,
        password_hash=FakePasswordHasher().hash("irrelevant-for-this-test"),
        roles={role},
    )
    identity.pull_domain_events()
    return identity


def _make_catalog_role(name: str) -> Role:
    return Role.create(
        name=RoleName.from_string(name),
        description=Description.from_string(f"{name} role, catalog."),
    )


class TestAssignRole:
    def test_assigns_an_existing_catalog_role(
        self, assign_role, identity_repository, role_repository
    ) -> None:
        identity = _make_identity()
        identity_repository.save(identity)
        teacher = _make_catalog_role("Teacher")
        role_repository.save(teacher)

        result = assign_role.execute(
            AssignRoleRequest(identity_id=str(identity.id), role_name="Teacher")
        )

        assert teacher in result.identity.roles

    def test_persists_the_updated_identity(
        self, assign_role, identity_repository, role_repository
    ) -> None:
        identity = _make_identity()
        identity_repository.save(identity)
        teacher = _make_catalog_role("Teacher")
        role_repository.save(teacher)

        assign_role.execute(
            AssignRoleRequest(identity_id=str(identity.id), role_name="Teacher")
        )

        saved = identity_repository.find_by_id(identity.id)
        assert saved is not None
        assert teacher in saved.roles

    def test_assigning_an_already_held_role_is_a_noop(
        self, assign_role, identity_repository, role_repository
    ) -> None:
        student = _make_catalog_role("Student")
        identity = Identity.create(
            email=Email.from_string("already.student@example.com"),
            actor_type=ActorType.USER,
            password_hash=FakePasswordHasher().hash("irrelevant"),
            roles={student},
        )
        identity.pull_domain_events()
        identity_repository.save(identity)
        role_repository.save(student)

        result = assign_role.execute(
            AssignRoleRequest(identity_id=str(identity.id), role_name="Student")
        )

        assert len(result.identity.roles) == 1

    def test_raises_when_identity_does_not_exist(
        self, assign_role, role_repository
    ) -> None:
        role_repository.save(_make_catalog_role("Teacher"))

        with pytest.raises(IdentityNotFoundError):
            assign_role.execute(
                AssignRoleRequest(
                    identity_id=str(IdentityId.new()), role_name="Teacher"
                )
            )

    def test_raises_when_role_does_not_exist_in_catalog(
        self, assign_role, identity_repository
    ) -> None:
        identity = _make_identity()
        identity_repository.save(identity)

        with pytest.raises(RoleNotFoundError):
            assign_role.execute(
                AssignRoleRequest(identity_id=str(identity.id), role_name="Ghost")
            )
