"""End-to-end test for the ChangePassword use case (UC-004)."""

from __future__ import annotations

import pytest

from apps.identity.use_cases import ChangePassword, ChangePasswordRequest
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.events import PasswordChanged
from domains.identity.src.exceptions import (
    CurrentPasswordIncorrectError,
    IdentityNotFoundError,
    InvalidPasswordPolicyError,
    NewPasswordMustDifferFromCurrentError,
)
from domains.identity.src.services import PasswordChangeService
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

_CURRENT_PASSWORD = "correct horse battery staple"


@pytest.fixture
def repository() -> InMemoryIdentityRepository:
    return InMemoryIdentityRepository()


@pytest.fixture
def password_hasher() -> FakePasswordHasher:
    return FakePasswordHasher()


@pytest.fixture
def change_password(
    repository: InMemoryIdentityRepository,
    password_hasher: FakePasswordHasher,
) -> ChangePassword:
    return ChangePassword(
        repository=repository,
        password_change_service=PasswordChangeService(password_hasher),
    )


def _seed_identity(
    repository: InMemoryIdentityRepository, password_hasher: FakePasswordHasher
) -> Identity:
    role = Role.create(
        name=RoleName.from_string("Student"),
        description=Description.from_string("Default role."),
    )
    identity = Identity.create(
        email=Email.from_string("student@example.com"),
        actor_type=ActorType.USER,
        password_hash=password_hasher.hash(_CURRENT_PASSWORD),
        roles={role},
    )
    identity.pull_domain_events()
    repository.save(identity)
    return identity


class TestChangePassword:
    def test_changes_the_password_with_correct_current_password(
        self, change_password, repository, password_hasher
    ) -> None:
        identity = _seed_identity(repository, password_hasher)

        change_password.execute(
            ChangePasswordRequest(
                identity_id=str(identity.id),
                current_password=_CURRENT_PASSWORD,
                new_password="a-brand-new-password",
            )
        )

        found = repository.find_by_id(identity.id)
        assert found is not None
        assert password_hasher.verify("a-brand-new-password", found.password_hash)

    def test_returns_password_changed_event(
        self, change_password, repository, password_hasher
    ) -> None:
        identity = _seed_identity(repository, password_hasher)

        result = change_password.execute(
            ChangePasswordRequest(
                identity_id=str(identity.id),
                current_password=_CURRENT_PASSWORD,
                new_password="a-brand-new-password",
            )
        )

        assert len(result.events) == 1
        assert isinstance(result.events[0], PasswordChanged)

    def test_raises_when_identity_does_not_exist(self, change_password) -> None:
        with pytest.raises(IdentityNotFoundError):
            change_password.execute(
                ChangePasswordRequest(
                    identity_id=str(IdentityId.new()),
                    current_password=_CURRENT_PASSWORD,
                    new_password="a-brand-new-password",
                )
            )

    def test_raises_when_current_password_is_wrong(
        self, change_password, repository, password_hasher
    ) -> None:
        identity = _seed_identity(repository, password_hasher)

        with pytest.raises(CurrentPasswordIncorrectError):
            change_password.execute(
                ChangePasswordRequest(
                    identity_id=str(identity.id),
                    current_password="wrong-password",
                    new_password="a-brand-new-password",
                )
            )

    def test_raises_when_new_password_matches_current(
        self, change_password, repository, password_hasher
    ) -> None:
        identity = _seed_identity(repository, password_hasher)

        with pytest.raises(NewPasswordMustDifferFromCurrentError):
            change_password.execute(
                ChangePasswordRequest(
                    identity_id=str(identity.id),
                    current_password=_CURRENT_PASSWORD,
                    new_password=_CURRENT_PASSWORD,
                )
            )

    def test_raises_when_new_password_fails_policy(
        self, change_password, repository, password_hasher
    ) -> None:
        identity = _seed_identity(repository, password_hasher)

        with pytest.raises(InvalidPasswordPolicyError):
            change_password.execute(
                ChangePasswordRequest(
                    identity_id=str(identity.id),
                    current_password=_CURRENT_PASSWORD,
                    new_password="short",
                )
            )
