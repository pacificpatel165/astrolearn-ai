"""End-to-end test for the ListPendingIdentities use case (Batch-25)."""

from __future__ import annotations

import pytest

from apps.identity.use_cases import ListPendingIdentities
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
def list_pending_identities(
    repository: InMemoryIdentityRepository,
) -> ListPendingIdentities:
    return ListPendingIdentities(repository=repository)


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


class TestListPendingIdentities:
    def test_returns_only_pending_identities(
        self, list_pending_identities, repository
    ) -> None:
        pending = _make_identity("still.pending@example.com")
        active = _make_identity("already.active@example.com")
        active.activate()
        repository.save(pending)
        repository.save(active)

        result = list_pending_identities.execute()

        assert [identity.id for identity in result.identities] == [pending.id]

    def test_returns_empty_list_when_nothing_pending(
        self, list_pending_identities
    ) -> None:
        result = list_pending_identities.execute()

        assert result.identities == []

    def test_each_pending_identity_still_carries_its_requested_role(
        self, list_pending_identities, repository
    ) -> None:
        # The whole reason Batch-25 exists: an Admin reviewing this list
        # needs the role each identity claimed, not just that it exists.
        teacher_applicant = _make_identity(
            "aspiring.teacher@example.com", role_name="Teacher"
        )
        repository.save(teacher_applicant)

        result = list_pending_identities.execute()

        assert len(result.identities) == 1
        role_names = {role.name.value for role in result.identities[0].roles}
        assert role_names == {"Teacher"}
