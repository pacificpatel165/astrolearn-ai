"""End-to-end test for the DeleteIdentity use case (Batch-37)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from apps.identity.use_cases import DeleteIdentity, DeleteIdentityRequest
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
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
def delete_identity(repository: InMemoryIdentityRepository) -> DeleteIdentity:
    return DeleteIdentity(repository=repository)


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


class TestDeleteIdentity:
    def test_deletes_a_pending_identity(self, delete_identity, repository) -> None:
        identity = _make_identity()
        repository.save(identity)

        delete_identity.execute(DeleteIdentityRequest(identity_id=str(identity.id)))

        assert repository.find_by_id(identity.id) is None

    def test_deletes_a_deactivated_identity(self, delete_identity, repository) -> None:
        identity = _make_identity()
        identity.deactivate()
        repository.save(identity)

        delete_identity.execute(DeleteIdentityRequest(identity_id=str(identity.id)))

        assert repository.find_by_id(identity.id) is None

    def test_frees_the_email_for_reregistration(
        self, delete_identity, repository
    ) -> None:
        """Batch-37's actual motivating scenario: after deletion, the
        email is available again."""
        identity = _make_identity("rejected@example.com")
        identity.deactivate()
        repository.save(identity)

        delete_identity.execute(DeleteIdentityRequest(identity_id=str(identity.id)))

        assert (
            repository.find_by_email(Email.from_string("rejected@example.com")) is None
        )

    def test_raises_when_identity_does_not_exist(self, delete_identity) -> None:
        with pytest.raises(IdentityNotFoundError):
            delete_identity.execute(
                DeleteIdentityRequest(identity_id=str(IdentityId.new()))
            )

    def test_raises_when_identity_is_active(self, delete_identity, repository) -> None:
        identity = _make_identity()
        identity.activate()
        repository.save(identity)

        with pytest.raises(InvalidIdentityStateError):
            delete_identity.execute(DeleteIdentityRequest(identity_id=str(identity.id)))

        # Guard runs before the repository call — nothing was removed.
        assert repository.find_by_id(identity.id) is not None

    def test_raises_when_identity_is_locked(self, delete_identity, repository) -> None:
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
            delete_identity.execute(DeleteIdentityRequest(identity_id=str(identity.id)))

        assert repository.find_by_id(identity.id) is not None
