"""Shared pytest fixtures for the Identity domain."""

from __future__ import annotations

import pytest

from domains.identity.src.entities import Permission
from domains.identity.src.value_objects import (
    Description,
    PermissionName,
    RoleName,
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
def permission(
    permission_name: PermissionName,
    description: Description,
) -> Permission:
    """Return a default Permission entity."""
    return Permission.create(
        name=permission_name,
        description=description,
    )
