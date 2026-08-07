"""Tests for the AuthenticationService Domain Service."""

from __future__ import annotations

import pytest

from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.exceptions import InvalidCredentialsError
from domains.identity.src.services import AuthenticationService
from domains.identity.src.value_objects import ActorType, Email

from ..repositories.fake_password_hasher import FakePasswordHasher
from ..repositories.in_memory_identity_repository import InMemoryIdentityRepository


def _make_identity(email: Email, plain_password: str, role: Role) -> Identity:
    hasher = FakePasswordHasher()
    return Identity.create(
        email=email,
        actor_type=ActorType.USER,
        password_hash=hasher.hash(plain_password),
        roles={role},
    )


class TestAuthenticationService:
    def test_authenticates_with_correct_credentials(self, email, role) -> None:
        repository = InMemoryIdentityRepository()
        identity = _make_identity(email, "correct horse battery staple", role)
        repository.save(identity)
        service = AuthenticationService(repository, FakePasswordHasher())

        found = service.authenticate(email, "correct horse battery staple")

        assert found.id == identity.id

    def test_raises_when_email_is_not_registered(self, email) -> None:
        repository = InMemoryIdentityRepository()
        service = AuthenticationService(repository, FakePasswordHasher())

        with pytest.raises(InvalidCredentialsError):
            service.authenticate(email, "whatever-password")

    def test_raises_when_password_is_wrong(self, email, role) -> None:
        repository = InMemoryIdentityRepository()
        identity = _make_identity(email, "correct horse battery staple", role)
        repository.save(identity)
        service = AuthenticationService(repository, FakePasswordHasher())

        with pytest.raises(InvalidCredentialsError):
            service.authenticate(email, "wrong-password")

    def test_unknown_email_and_wrong_password_raise_the_same_error(
        self, email, role
    ) -> None:
        """Both failure modes must be indistinguishable to the caller —
        that's the whole point of collapsing them into one exception.
        """
        repository = InMemoryIdentityRepository()
        identity = _make_identity(email, "correct horse battery staple", role)
        repository.save(identity)
        service = AuthenticationService(repository, FakePasswordHasher())

        unknown_email = Email.from_string("nobody@example.com")

        with pytest.raises(InvalidCredentialsError, match="Invalid email or password."):
            service.authenticate(unknown_email, "whatever-password")

        with pytest.raises(InvalidCredentialsError, match="Invalid email or password."):
            service.authenticate(email, "wrong-password")

    def test_returns_a_non_active_identity_when_credentials_are_correct(
        self, email, role
    ) -> None:
        """AuthenticationService deliberately doesn't check status — a
        still-Pending identity with correct credentials authenticates
        successfully here. Enforcing "must be Active" is
        Identity.record_login()'s job, called next by AuthenticateIdentity.
        """
        repository = InMemoryIdentityRepository()
        identity = _make_identity(email, "correct horse battery staple", role)
        repository.save(identity)
        service = AuthenticationService(repository, FakePasswordHasher())

        found = service.authenticate(email, "correct horse battery staple")

        assert not found.is_active
