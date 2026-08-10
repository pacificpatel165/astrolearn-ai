"""End-to-end test for the ListAllIdentities use case (Batch-38c)."""

from __future__ import annotations

import pytest

from apps.identity.use_cases import ListAllIdentities
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    Email,
    RoleName,
)
from domains.identity.tests.repositories.fake_password_hasher import (
    FakePasswordHasher,
)
from domains.identity.tests.repositories.in_memory_identity_repository import (
    InMemoryIdentityRepository,
)


@pytest.fixture
def repository() -> InMemoryIdentityRepository:
    return InMemoryIdentityRepository()


@pytest.fixture
def list_all_identities(
    repository: InMemoryIdentityRepository,
) -> ListAllIdentities:
    return ListAllIdentities(repository=repository)


def _make_identity(email: str, role_name: str = "Student") -> Identity:
    role = Role.create(
        name=RoleName.from_string(role_name),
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


class TestListAllIdentities:
    def test_returns_identities_regardless_of_status(
        self, list_all_identities, repository
    ) -> None:
        pending = _make_identity("still.pending@example.com")
        active = _make_identity("already.active@example.com")
        active.activate()
        deactivated = _make_identity("rejected.signup@example.com")
        deactivated.deactivate()
        repository.save(pending)
        repository.save(active)
        repository.save(deactivated)

        result = list_all_identities.execute()

        returned_ids = {identity.id for identity in result.identities}
        assert returned_ids == {pending.id, active.id, deactivated.id}

    def test_returns_empty_list_when_nothing_registered(
        self, list_all_identities
    ) -> None:
        result = list_all_identities.execute()

        assert result.identities == []

    def test_each_identity_still_carries_its_roles(
        self, list_all_identities, repository
    ) -> None:
        teacher = _make_identity("teacher.overall@example.com", role_name="Teacher")
        repository.save(teacher)

        result = list_all_identities.execute()

        assert len(result.identities) == 1
        role_names = {role.name.value for role in result.identities[0].roles}
        assert role_names == {"Teacher"}
