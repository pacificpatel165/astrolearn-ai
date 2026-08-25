"""Tests for Identity Aggregate creation."""

from __future__ import annotations

import pytest

from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.exceptions import IdentityMustHaveAtLeastOneRoleError
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    Email,
    IdentityStatus,
    PasswordHash,
    RoleName,
)


class TestIdentityCreation:
    def test_create_identity(self):
        role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Student Role"),
        )

        identity = Identity.create(
            email=Email.from_string("student@test.com"),
            password_hash=PasswordHash.from_string("$2b$12$abcdefghijklmnopqrstuv"),
            actor_type=ActorType.USER,
            roles={role},
        )

        assert identity.email == Email.from_string("student@test.com")

        assert identity.status == IdentityStatus.PENDING_VERIFICATION

        assert identity.roles == frozenset({role})

    def test_default_version(self):
        role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Student Role"),
        )

        identity = Identity.create(
            email=Email.from_string("student@test.com"),
            password_hash=PasswordHash.from_string("$2b$12$abcdefghijklmnopqrstuv"),
            actor_type=ActorType.USER,
            roles={role},
        )

        assert identity.version == 1

    def test_default_timestamps(self):
        role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Student Role"),
        )

        identity = Identity.create(
            email=Email.from_string("student@test.com"),
            password_hash=PasswordHash.from_string("$2b$12$abcdefghijklmnopqrstuv"),
            actor_type=ActorType.USER,
            roles={role},
        )

        assert identity.created_at is not None
        assert identity.updated_at is None
        assert identity.last_login_at is None

    def test_default_lock_metadata(self):
        role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Student Role"),
        )

        identity = Identity.create(
            email=Email.from_string("student@test.com"),
            password_hash=PasswordHash.from_string("$2b$12$abcdefghijklmnopqrstuv"),
            actor_type=ActorType.USER,
            roles={role},
        )

        assert identity.lock_metadata is None
        assert identity.is_locked is False

    def test_is_active_returns_false(self):
        role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Student Role"),
        )

        identity = Identity.create(
            email=Email.from_string("student@test.com"),
            password_hash=PasswordHash.from_string("$2b$12$abcdefghijklmnopqrstuv"),
            actor_type=ActorType.USER,
            roles={role},
        )

        assert identity.is_active is False

    def test_has_role(self):
        role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Student Role"),
        )

        identity = Identity.create(
            email=Email.from_string("student@test.com"),
            password_hash=PasswordHash.from_string("$2b$12$abcdefghijklmnopqrstuv"),
            actor_type=ActorType.USER,
            roles={role},
        )

        assert identity.has_role(role)

    def test_roles_returns_frozenset(self):
        role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Student Role"),
        )

        identity = Identity.create(
            email=Email.from_string("student@test.com"),
            password_hash=PasswordHash.from_string("$2b$12$abcdefghijklmnopqrstuv"),
            actor_type=ActorType.USER,
            roles={role},
        )

        assert isinstance(identity.roles, frozenset)

    def test_actor_type_is_set(self):
        role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Student Role"),
        )

        identity = Identity.create(
            email=Email.from_string("student@test.com"),
            password_hash=PasswordHash.from_string("$2b$12$abcdefghijklmnopqrstuv"),
            actor_type=ActorType.SERVICE,
            roles={role},
        )

        assert identity.actor_type == ActorType.SERVICE

    def test_create_without_roles_raises_value_error(self):
        with pytest.raises(
            IdentityMustHaveAtLeastOneRoleError,
            match="Identity must have at least one role.",
        ):
            Identity.create(
                email=Email.from_string("student@test.com"),
                password_hash=PasswordHash.from_string("$2b$12$abcdefghijklmnopqrstuv"),
                actor_type=ActorType.USER,
                roles=set(),
            )
