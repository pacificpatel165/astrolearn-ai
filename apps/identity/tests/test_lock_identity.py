"""End-to-end test for the LockIdentity use case (UC-008)."""

from __future__ import annotations

import pytest

from apps.identity.use_cases import LockIdentity, LockIdentityRequest
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.events import IdentityLocked
from domains.identity.src.exceptions import (
    IdentityNotFoundError,
    InvalidIdentityStateError,
    InvalidLockReasonError,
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


@pytest.fixture
def repository() -> InMemoryIdentityRepository:
    return InMemoryIdentityRepository()


@pytest.fixture
def lock_identity(repository: InMemoryIdentityRepository) -> LockIdentity:
    return LockIdentity(repository=repository)


def _make_active_identity(email: str = "student@example.com") -> Identity:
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
    identity.pull_domain_events()
    return identity


class TestLockIdentity:
    def test_locks_an_active_identity(self, lock_identity, repository) -> None:
        identity = _make_active_identity()
        repository.save(identity)

        result = lock_identity.execute(
            LockIdentityRequest(
                identity_id=str(identity.id),
                reason="ADMIN_SECURITY_ACTION",
                locked_by="admin@example.com",
            )
        )

        assert result.identity.is_locked

    def test_persists_the_lock_metadata(self, lock_identity, repository) -> None:
        identity = _make_active_identity()
        repository.save(identity)

        lock_identity.execute(
            LockIdentityRequest(
                identity_id=str(identity.id),
                reason="ADMIN_SECURITY_ACTION",
                locked_by="admin@example.com",
            )
        )

        found = repository.find_by_id(identity.id)
        assert found is not None
        assert found.lock_metadata is not None
        assert found.lock_metadata.locked_by == "admin@example.com"

    def test_returns_identity_locked_event(self, lock_identity, repository) -> None:
        identity = _make_active_identity()
        repository.save(identity)

        result = lock_identity.execute(
            LockIdentityRequest(
                identity_id=str(identity.id),
                reason="SYSTEM_TOO_MANY_FAILED_LOGIN_ATTEMPTS",
                locked_by="SYSTEM",
            )
        )

        assert len(result.events) == 1
        assert isinstance(result.events[0], IdentityLocked)

    def test_raises_when_identity_does_not_exist(self, lock_identity) -> None:
        with pytest.raises(IdentityNotFoundError):
            lock_identity.execute(
                LockIdentityRequest(
                    identity_id=str(IdentityId.new()),
                    reason="ADMIN_SECURITY_ACTION",
                    locked_by="admin@example.com",
                )
            )

    def test_raises_when_reason_is_invalid(self, lock_identity, repository) -> None:
        identity = _make_active_identity()
        repository.save(identity)

        with pytest.raises(InvalidLockReasonError):
            lock_identity.execute(
                LockIdentityRequest(
                    identity_id=str(identity.id),
                    reason="NOT_A_REAL_REASON",
                    locked_by="admin@example.com",
                )
            )

    def test_raises_when_identity_is_not_active(
        self, lock_identity, repository
    ) -> None:
        role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Default role."),
        )
        pending_identity = Identity.create(
            email=Email.from_string("pending@example.com"),
            actor_type=ActorType.USER,
            password_hash=FakePasswordHasher().hash("irrelevant-for-this-test"),
            roles={role},
        )
        repository.save(pending_identity)

        with pytest.raises(InvalidIdentityStateError):
            lock_identity.execute(
                LockIdentityRequest(
                    identity_id=str(pending_identity.id),
                    reason="ADMIN_SECURITY_ACTION",
                    locked_by="admin@example.com",
                )
            )
