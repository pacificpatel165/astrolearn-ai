"""Shared pytest fixtures for the Identity domain."""

from __future__ import annotations

import pytest

from domains.identity.src.entities import Permission, Role
from domains.identity.src.value_objects import Description, PermissionName, RoleName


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
