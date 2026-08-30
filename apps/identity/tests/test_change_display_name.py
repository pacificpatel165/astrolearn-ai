"""End-to-end test for the ChangeDisplayName use case (Session 3, Batch 16)."""

from __future__ import annotations

import pytest

from apps.identity.use_cases import ChangeDisplayName, ChangeDisplayNameRequest
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.events import DisplayNameChanged
from domains.identity.src.exceptions import (
    IdentityNotFoundError,
    InvalidDisplayNameError,
)
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    DisplayName,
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
def change_display_name(
    repository: InMemoryIdentityRepository,
) -> ChangeDisplayName:
    return ChangeDisplayName(repository=repository)


def _seed_identity(repository: InMemoryIdentityRepository) -> Identity:
    role = Role.create(
        name=RoleName.from_string("Student"),
        description=Description.from_string("Default role."),
    )
    identity = Identity.create(
        email=Email.from_string("student@example.com"),
        actor_type=ActorType.USER,
        password_hash=FakePasswordHasher().hash("a-strong-password"),
        roles={role},
        display_name=DisplayName.from_string("Original Name"),
    )
    identity.pull_domain_events()
    repository.save(identity)
    return identity


class TestChangeDisplayName:
    def test_changes_the_display_name(
        self, change_display_name: ChangeDisplayName, repository
    ) -> None:
        identity = _seed_identity(repository)

        change_display_name.execute(
            ChangeDisplayNameRequest(
                identity_id=str(identity.id),
                display_name="New Name",
            )
        )

        found = repository.find_by_id(identity.id)
        assert found is not None
        assert str(found.display_name) == "New Name"

    def test_returns_display_name_changed_event(
        self, change_display_name: ChangeDisplayName, repository
    ) -> None:
        identity = _seed_identity(repository)

        result = change_display_name.execute(
            ChangeDisplayNameRequest(
                identity_id=str(identity.id),
                display_name="New Name",
            )
        )

        assert len(result.events) == 1
        assert isinstance(result.events[0], DisplayNameChanged)

    def test_is_a_no_op_when_display_name_is_unchanged(
        self, change_display_name: ChangeDisplayName, repository
    ) -> None:
        identity = _seed_identity(repository)

        result = change_display_name.execute(
            ChangeDisplayNameRequest(
                identity_id=str(identity.id),
                display_name="Original Name",
            )
        )

        assert result.events == []

    def test_raises_when_identity_does_not_exist(
        self, change_display_name: ChangeDisplayName
    ) -> None:
        with pytest.raises(IdentityNotFoundError):
            change_display_name.execute(
                ChangeDisplayNameRequest(
                    identity_id=str(IdentityId.new()),
                    display_name="New Name",
                )
            )

    def test_raises_when_display_name_is_empty(
        self, change_display_name: ChangeDisplayName, repository
    ) -> None:
        identity = _seed_identity(repository)

        with pytest.raises(InvalidDisplayNameError):
            change_display_name.execute(
                ChangeDisplayNameRequest(
                    identity_id=str(identity.id),
                    display_name="   ",
                )
            )
