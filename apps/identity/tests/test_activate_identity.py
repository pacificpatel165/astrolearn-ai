"""End-to-end test for the ActivateIdentity use case (UC-009)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from apps.identity.use_cases import ActivateIdentity, ActivateIdentityRequest
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.events import IdentityActivated
from domains.identity.src.exceptions import (
    IdentityNotFoundError,
    InvalidIdentityStateError,
)
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    Email,
    IdentityId,
    LockMetadata,
    LockReason,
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
def activate_identity(repository: InMemoryIdentityRepository) -> ActivateIdentity:
    return ActivateIdentity(repository=repository)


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
    # Drain the IdentityRegistered event .create() just recorded — matches
    # what RegisterIdentity.execute() does in production (it pulls events
    # immediately after creating the aggregate, before returning it). Skip
    # this and a freshly-created test identity carries a leftover event
    # that no real caller would ever see by the time ActivateIdentity gets
    # its hands on it.
    identity.pull_domain_events()
    return identity


class TestActivateIdentity:
    def test_activates_a_pending_identity(self, activate_identity, repository) -> None:
        identity = _make_identity()
        repository.save(identity)

        result = activate_identity.execute(
            ActivateIdentityRequest(identity_id=str(identity.id))
        )

        assert result.identity.is_active

    def test_persists_the_activated_identity(
        self, activate_identity, repository
    ) -> None:
        identity = _make_identity()
        repository.save(identity)

        activate_identity.execute(ActivateIdentityRequest(identity_id=str(identity.id)))

        found = repository.find_by_id(identity.id)
        assert found is not None
        assert found.is_active

    def test_returns_identity_activated_event(
        self, activate_identity, repository
    ) -> None:
        identity = _make_identity()
        repository.save(identity)

        result = activate_identity.execute(
            ActivateIdentityRequest(identity_id=str(identity.id))
        )

        assert len(result.events) == 1
        assert isinstance(result.events[0], IdentityActivated)

    def test_raises_when_identity_does_not_exist(self, activate_identity) -> None:
        with pytest.raises(IdentityNotFoundError):
            activate_identity.execute(
                ActivateIdentityRequest(identity_id=str(IdentityId.new()))
            )

    def test_raises_when_identity_is_locked(
        self, activate_identity, repository
    ) -> None:
        identity = _make_identity()
        identity.activate()
        identity.lock(
            LockMetadata(
                reason=LockReason.ADMIN_SECURITY_ACTION,
                locked_at=datetime.now(UTC),
                locked_by="admin@example.com",
            )
        )
        repository.save(identity)

        with pytest.raises(InvalidIdentityStateError):
            activate_identity.execute(
                ActivateIdentityRequest(identity_id=str(identity.id))
            )
