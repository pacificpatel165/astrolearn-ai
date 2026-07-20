"""Role Entity."""

from __future__ import annotations

from typing import Final

from domains.identity.src.entities.permission import Permission
from domains.identity.src.value_objects import (
    Description,
    RoleId,
    RoleName,
)


class Role:
    """Represents a role within the Identity domain."""

    __slots__: Final = (
        "_id",
        "_name",
        "_description",
        "_permissions",
    )

    def __init__(
        self,
        *,
        id: RoleId,
        name: RoleName,
        description: Description,
        permissions: set[Permission] | None = None,
    ) -> None:
        """Initialize an existing Role.

        Args:
            id: Role identifier.
            name: Role name.
            description: Role description.
            permissions: Assigned permissions.
        """
        self._id = id
        self._name = name
        self._description = description
        self._permissions = set() if permissions is None else set(permissions)

    @classmethod
    def create(cls, *, name: RoleName, description: Description) -> "Role":
        """Create a new Role."""
        return cls(
            id=RoleId.new(),
            name=name,
            description=description,
        )

    @property
    def id(self) -> RoleId:
        """Return role identifier."""
        return self._id

    @property
    def name(self) -> RoleName:
        """Return role name."""
        return self._name

    @property
    def description(self) -> Description:
        """Return role description."""
        return self._description

    @property
    def permissions(self) -> frozenset[Permission]:
        """Return assigned permissions."""
        return frozenset(self._permissions)

    def rename(self, name: RoleName) -> None:
        """Rename the role."""
        if self._name == name:
            return

        self._name = name

    def change_description(self, description: Description) -> None:
        """Update the role description."""
        if self._description == description:
            return

        self._description = description

    def add_permission(self, permission: Permission) -> None:
        """Assign a permission."""
        if permission in self._permissions:
            return
        self._permissions.add(permission)

    def remove_permission(self, permission: Permission) -> None:
        """Remove a permission."""
        self._permissions.discard(permission)

    def has_permission(self, permission: Permission) -> bool:
        """Return True if permission is assigned."""
        return permission in self._permissions

    def clear_permissions(self) -> None:
        """Remove all assigned permissions."""
        self._permissions.clear()

    def __eq__(self, other: object) -> bool:
        """Compare Roles by identity."""
        if not isinstance(other, Role):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on RoleId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"Role(id={self.id!r}, name={self.name!r})"
