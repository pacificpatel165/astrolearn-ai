"""End-to-end test for the UnlockIdentity use case (companion to UC-008)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from apps.identity.use_cases import UnlockIdentity, UnlockIdentityRequest
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.events import IdentityUnlocked
from domains.identity.src.exceptions import IdentityNotFoundError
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
def unlock_identity(repository: InMemoryIdentityRepository) -> UnlockIdentity:
    return UnlockIdentity(repository=repository)


def _make_locked_identity(email: str = "student@example.com") -> Identity:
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
    identity.activate()
    identity.lock(
        LockMetadata(
            reason=LockReason.ADMIN_SECURITY_ACTION,
            locked_at=datetime.now(UTC),
            locked_by="admin@example.com",
        )
    )
    identity.pull_domain_events()
    return identity


class TestUnlockIdentity:
    def test_unlocks_a_locked_identity(self, unlock_identity, repository) -> None:
        identity = _make_locked_identity()
        repository.save(identity)

        result = unlock_identity.execute(
            UnlockIdentityRequest(identity_id=str(identity.id))
        )

        assert result.identity.is_active
        assert not result.identity.is_locked

    def test_clears_the_lock_metadata(self, unlock_identity, repository) -> None:
        identity = _make_locked_identity()
        repository.save(identity)

        unlock_identity.execute(UnlockIdentityRequest(identity_id=str(identity.id)))

        found = repository.find_by_id(identity.id)
        assert found is not None
        assert found.lock_metadata is None

    def test_returns_identity_unlocked_event(self, unlock_identity, repository) -> None:
        identity = _make_locked_identity()
        repository.save(identity)

        result = unlock_identity.execute(
            UnlockIdentityRequest(identity_id=str(identity.id))
        )

        assert len(result.events) == 1
        assert isinstance(result.events[0], IdentityUnlocked)

    def test_raises_when_identity_does_not_exist(self, unlock_identity) -> None:
        with pytest.raises(IdentityNotFoundError):
            unlock_identity.execute(
                UnlockIdentityRequest(identity_id=str(IdentityId.new()))
            )
