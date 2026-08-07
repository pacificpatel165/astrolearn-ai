"""End-to-end test for the DeactivateIdentity use case (UC-010)."""

from __future__ import annotations

import pytest

from apps.identity.use_cases import DeactivateIdentity, DeactivateIdentityRequest
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.events import IdentityDeactivated
from domains.identity.src.exceptions import IdentityNotFoundError
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    Email,
    IdentityId,
    IdentityStatus,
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
def deactivate_identity(
    repository: InMemoryIdentityRepository,
) -> DeactivateIdentity:
    return DeactivateIdentity(repository=repository)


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
    identity.pull_domain_events()  # drain IdentityRegistered, as RegisterIdentity does
    return identity


class TestDeactivateIdentity:
    def test_deactivates_a_pending_identity(
        self, deactivate_identity, repository
    ) -> None:
        identity = _make_identity()
        repository.save(identity)

        result = deactivate_identity.execute(
            DeactivateIdentityRequest(identity_id=str(identity.id))
        )

        assert result.identity.status == IdentityStatus.DEACTIVATED

    def test_deactivates_an_active_identity(
        self, deactivate_identity, repository
    ) -> None:
        identity = _make_identity()
        identity.activate()
        repository.save(identity)

        result = deactivate_identity.execute(
            DeactivateIdentityRequest(identity_id=str(identity.id))
        )

        assert result.identity.status == IdentityStatus.DEACTIVATED

    def test_persists_the_deactivation(self, deactivate_identity, repository) -> None:
        identity = _make_identity()
        repository.save(identity)

        deactivate_identity.execute(
            DeactivateIdentityRequest(identity_id=str(identity.id))
        )

        found = repository.find_by_id(identity.id)
        assert found is not None
        assert found.status == IdentityStatus.DEACTIVATED

    def test_returns_identity_deactivated_event(
        self, deactivate_identity, repository
    ) -> None:
        identity = _make_identity()
        repository.save(identity)

        result = deactivate_identity.execute(
            DeactivateIdentityRequest(identity_id=str(identity.id))
        )

        assert len(result.events) == 1
        assert isinstance(result.events[0], IdentityDeactivated)

    def test_raises_when_identity_does_not_exist(self, deactivate_identity) -> None:
        with pytest.raises(IdentityNotFoundError):
            deactivate_identity.execute(
                DeactivateIdentityRequest(identity_id=str(IdentityId.new()))
            )
