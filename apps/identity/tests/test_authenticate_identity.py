"""End-to-end test for the AuthenticateIdentity use case (UC-003).

Same shape as test_register_identity.py: exercises the use case (apps/),
the domain service, the aggregate, and both ports together, wired with
fakes standing in for infrastructure that doesn't exist yet.
"""

from __future__ import annotations

import pytest

from apps.identity.use_cases import AuthenticateIdentity, AuthenticateIdentityRequest
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.exceptions import (
    InvalidCredentialsError,
    InvalidIdentityStateError,
)
from domains.identity.src.services import AuthenticationService
from domains.identity.src.value_objects import ActorType, Description, Email, RoleName
from domains.identity.tests.repositories.fake_password_hasher import (
    FakePasswordHasher,
)
from domains.identity.tests.repositories.in_memory_identity_repository import (
    InMemoryIdentityRepository,
)

_PASSWORD = "correct horse battery staple"


@pytest.fixture
def repository() -> InMemoryIdentityRepository:
    return InMemoryIdentityRepository()


@pytest.fixture
def password_hasher() -> FakePasswordHasher:
    return FakePasswordHasher()


@pytest.fixture
def authenticate_identity(
    repository: InMemoryIdentityRepository,
    password_hasher: FakePasswordHasher,
) -> AuthenticateIdentity:
    return AuthenticateIdentity(
        repository=repository,
        authentication_service=AuthenticationService(repository, password_hasher),
    )


def _seed_identity(
    repository: InMemoryIdentityRepository,
    password_hasher: FakePasswordHasher,
    *,
    email: str = "student@example.com",
    activate: bool = True,
) -> Identity:
    role = Role.create(
        name=RoleName.from_string("Student"),
        description=Description.from_string("Default role."),
    )
    identity = Identity.create(
        email=Email.from_string(email),
        actor_type=ActorType.USER,
        password_hash=password_hasher.hash(_PASSWORD),
        roles={role},
    )
    if activate:
        identity.activate()
    repository.save(identity)
    return identity


class TestAuthenticateIdentity:
    def test_authenticates_an_active_identity_with_correct_credentials(
        self, authenticate_identity, repository, password_hasher
    ) -> None:
        seeded = _seed_identity(repository, password_hasher)

        result = authenticate_identity.execute(
            AuthenticateIdentityRequest(email="student@example.com", password=_PASSWORD)
        )

        assert result.identity.id == seeded.id

    def test_records_the_login_on_the_persisted_identity(
        self, authenticate_identity, repository, password_hasher
    ) -> None:
        seeded = _seed_identity(repository, password_hasher)
        assert seeded.last_login_at is None

        authenticate_identity.execute(
            AuthenticateIdentityRequest(email="student@example.com", password=_PASSWORD)
        )

        found = repository.find_by_id(seeded.id)
        assert found is not None
        assert found.last_login_at is not None

    def test_raises_when_email_is_not_registered(self, authenticate_identity) -> None:
        with pytest.raises(InvalidCredentialsError):
            authenticate_identity.execute(
                AuthenticateIdentityRequest(
                    email="nobody@example.com", password=_PASSWORD
                )
            )

    def test_raises_when_password_is_wrong(
        self, authenticate_identity, repository, password_hasher
    ) -> None:
        _seed_identity(repository, password_hasher)

        with pytest.raises(InvalidCredentialsError):
            authenticate_identity.execute(
                AuthenticateIdentityRequest(
                    email="student@example.com", password="wrong-password"
                )
            )

    def test_raises_when_identity_is_not_active(
        self, authenticate_identity, repository, password_hasher
    ) -> None:
        _seed_identity(repository, password_hasher, activate=False)

        with pytest.raises(InvalidIdentityStateError):
            authenticate_identity.execute(
                AuthenticateIdentityRequest(
                    email="student@example.com", password=_PASSWORD
                )
            )
