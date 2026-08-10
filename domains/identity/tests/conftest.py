"""Shared pytest fixtures for the Identity domain."""

from __future__ import annotations

import pytest

from domains.identity.src.entities import Permission, Role
from domains.identity.src.value_objects import Description, PermissionName, RoleName
from datetime import UTC, datetime

from domains.identity.src.aggregates import Identity
from domains.identity.src.value_objects import (
    ActorType,
    Email,
    LockMetadata,
    LockReason,
    PasswordHash,
)


@pytest.fixture
def description() -> Description:
    """Return a default Description."""
    return Description.from_string("Read knowledge articles.")


@pytest.fixture
def permission_name() -> PermissionName:
    """Return a default PermissionName."""
    return PermissionName.from_string("knowledge:read")


@pytest.fixture
def role_name() -> RoleName:
    """Return a default RoleName."""
    return RoleName.from_string("Administrator")


@pytest.fixture
def permission(permission_name: PermissionName, description: Description) -> Permission:
    """Return a default Permission entity."""
    return Permission.create(
        name=permission_name,
        description=description,
    )


@pytest.fixture
def role(role_name: RoleName, description: Description) -> Role:
    """Return a default role."""
    return Role.create(
        name=role_name,
        description=description,
    )


@pytest.fixture
def read_permission() -> Permission:
    """Return a read permission."""
    return Permission.create(
        name=PermissionName.from_string("knowledge:read"),
        description=Description.from_string("Read knowledge."),
    )


@pytest.fixture
def update_permission() -> Permission:
    """Return an update permission."""
    return Permission.create(
        name=PermissionName.from_string("knowledge:update"),
        description=Description.from_string("Update knowledge."),
    )


###############################################################################
# Identity Fixtures
###############################################################################


@pytest.fixture
def email() -> Email:
    """Return a default email."""
    return Email.from_string("admin@example.com")


@pytest.fixture
def actor_type() -> ActorType:
    """Return a default actor type."""
    return ActorType.USER


@pytest.fixture
def password_hash() -> PasswordHash:
    """Return a default password hash."""
    return PasswordHash.from_string(
        "$2b$12$abcdefghijklmnopqrstuvwxyz1234567890ABCDEFGHIJK"
    )


@pytest.fixture
def admin_lock_metadata() -> LockMetadata:
    """Return admin lock metadata."""
    return LockMetadata(
        reason=LockReason.ADMIN_SECURITY_ACTION,
        locked_at=datetime.now(UTC),
        locked_by="admin@example.com",
    )


@pytest.fixture
def system_lock_metadata() -> LockMetadata:
    """Return system lock metadata."""
    return LockMetadata(
        reason=LockReason.SYSTEM_TOO_MANY_FAILED_LOGIN_ATTEMPTS,
        locked_at=datetime.now(UTC),
        locked_by="SYSTEM",
    )


@pytest.fixture
def identity(
    email: Email,
    actor_type: ActorType,
    password_hash: PasswordHash,
    role: Role,
) -> Identity:
    """Return a pending identity."""
    return Identity.create(
        email=email,
        actor_type=actor_type,
        password_hash=password_hash,
        roles={role},
    )


@pytest.fixture
def active_identity(identity: Identity) -> Identity:
    """Return an active identity."""
    identity.activate()
    return identity


@pytest.fixture
def locked_identity(
    active_identity: Identity,
    admin_lock_metadata: LockMetadata,
) -> Identity:
    """Return a locked identity."""
    active_identity.lock(admin_lock_metadata)
    return active_identity


@pytest.fixture
def deactivated_identity(active_identity: Identity) -> Identity:
    """Return a deactivated identity — Batch-36's per-status login
    message tests need this state distinct from `identity` (still
    PENDING_VERIFICATION) and `locked_identity`.
    """
    active_identity.deactivate()
    return active_identity
