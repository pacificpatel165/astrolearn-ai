"""End-to-end test for the RevokeRole use case (Batch-39b)."""

from __future__ import annotations

import pytest

from apps.identity.use_cases import RevokeRole, RevokeRoleRequest
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.exceptions import (
    IdentityMustHaveAtLeastOneRoleError,
    IdentityNotFoundError,
    RoleNotFoundError,
)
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
def revoke_role(
    identity_repository: InMemoryIdentityRepository,
    role_repository: InMemoryRoleRepository,
) -> RevokeRole:
    return RevokeRole(
        identity_repository=identity_repository, role_repository=role_repository
    )


def _make_catalog_role(name: str) -> Role:
    return Role.create(
        name=RoleName.from_string(name),
        description=Description.from_string(f"{name} role, catalog."),
    )


def _make_identity_with_roles(email: str, roles: set[Role]) -> Identity:
    identity = Identity.create(
        email=Email.from_string(email),
        actor_type=ActorType.USER,
        password_hash=FakePasswordHasher().hash("irrelevant-for-this-test"),
        roles=roles,
    )
    identity.pull_domain_events()
    return identity


class TestRevokeRole:
    def test_revokes_a_held_role(
        self, revoke_role, identity_repository, role_repository
    ) -> None:
        student = _make_catalog_role("Student")
        teacher = _make_catalog_role("Teacher")
        identity = _make_identity_with_roles(
            "dual.role@example.com", {student, teacher}
        )
        identity_repository.save(identity)
        role_repository.save(student)
        role_repository.save(teacher)

        result = revoke_role.execute(
            RevokeRoleRequest(identity_id=str(identity.id), role_name="Teacher")
        )

        assert teacher not in result.identity.roles
        assert student in result.identity.roles

    def test_persists_the_updated_identity(
        self, revoke_role, identity_repository, role_repository
    ) -> None:
        student = _make_catalog_role("Student")
        teacher = _make_catalog_role("Teacher")
        identity = _make_identity_with_roles(
            "persisted.revoke@example.com", {student, teacher}
        )
        identity_repository.save(identity)
        role_repository.save(student)
        role_repository.save(teacher)

        revoke_role.execute(
            RevokeRoleRequest(identity_id=str(identity.id), role_name="Teacher")
        )

        saved = identity_repository.find_by_id(identity.id)
        assert saved is not None
        assert teacher not in saved.roles

    def test_raises_when_revoking_the_last_role(
        self, revoke_role, identity_repository, role_repository
    ) -> None:
        student = _make_catalog_role("Student")
        identity = _make_identity_with_roles("only.role@example.com", {student})
        identity_repository.save(identity)
        role_repository.save(student)

        with pytest.raises(IdentityMustHaveAtLeastOneRoleError):
            revoke_role.execute(
                RevokeRoleRequest(identity_id=str(identity.id), role_name="Student")
            )

    def test_revoking_a_role_not_held_is_a_noop(
        self, revoke_role, identity_repository, role_repository
    ) -> None:
        student = _make_catalog_role("Student")
        teacher = _make_catalog_role("Teacher")
        identity = _make_identity_with_roles("not.holding@example.com", {student})
        identity_repository.save(identity)
        role_repository.save(student)
        role_repository.save(teacher)

        result = revoke_role.execute(
            RevokeRoleRequest(identity_id=str(identity.id), role_name="Teacher")
        )

        assert student in result.identity.roles
        assert len(result.identity.roles) == 1

    def test_raises_when_identity_does_not_exist(
        self, revoke_role, role_repository
    ) -> None:
        role_repository.save(_make_catalog_role("Teacher"))

        with pytest.raises(IdentityNotFoundError):
            revoke_role.execute(
                RevokeRoleRequest(
                    identity_id=str(IdentityId.new()), role_name="Teacher"
                )
            )

    def test_raises_when_role_does_not_exist_in_catalog(
        self, revoke_role, identity_repository
    ) -> None:
        student = _make_catalog_role("Student")
        identity = _make_identity_with_roles("no.catalog.role@example.com", {student})
        identity_repository.save(identity)

        with pytest.raises(RoleNotFoundError):
            revoke_role.execute(
                RevokeRoleRequest(identity_id=str(identity.id), role_name="Ghost")
            )
