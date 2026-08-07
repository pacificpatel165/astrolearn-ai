"""Tests for the PasswordChangeService Domain Service."""

from __future__ import annotations

import pytest

from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.exceptions import (
    CurrentPasswordIncorrectError,
    NewPasswordMustDifferFromCurrentError,
)
from domains.identity.src.services import PasswordChangeService
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    Email,
    PlainPassword,
    RoleName,
)

from ..repositories.fake_password_hasher import FakePasswordHasher

_CURRENT_PASSWORD = "correct horse battery staple"


def _make_identity(hasher: FakePasswordHasher) -> Identity:
    role = Role.create(
        name=RoleName.from_string("Student"),
        description=Description.from_string("Default role."),
    )
    return Identity.create(
        email=Email.from_string("student@example.com"),
        actor_type=ActorType.USER,
        password_hash=hasher.hash(_CURRENT_PASSWORD),
        roles={role},
    )


class TestPasswordChangeService:
    def test_returns_a_new_hash_when_current_password_is_correct(self) -> None:
        hasher = FakePasswordHasher()
        identity = _make_identity(hasher)
        service = PasswordChangeService(hasher)

        new_hash = service.prepare_new_password_hash(
            identity, _CURRENT_PASSWORD, PlainPassword.from_string("a-new-password")
        )

        assert hasher.verify("a-new-password", new_hash)

    def test_raises_when_current_password_is_wrong(self) -> None:
        hasher = FakePasswordHasher()
        identity = _make_identity(hasher)
        service = PasswordChangeService(hasher)

        with pytest.raises(CurrentPasswordIncorrectError):
            service.prepare_new_password_hash(
                identity, "wrong-password", PlainPassword.from_string("a-new-password")
            )

    def test_raises_when_new_password_matches_current_password(self) -> None:
        hasher = FakePasswordHasher()
        identity = _make_identity(hasher)
        service = PasswordChangeService(hasher)

        with pytest.raises(NewPasswordMustDifferFromCurrentError):
            service.prepare_new_password_hash(
                identity,
                _CURRENT_PASSWORD,
                PlainPassword.from_string(_CURRENT_PASSWORD),
            )
