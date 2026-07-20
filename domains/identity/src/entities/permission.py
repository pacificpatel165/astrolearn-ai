"""Permission Entity."""

from __future__ import annotations

from domains.identity.src.value_objects.description import Description
from domains.identity.src.value_objects.permission_id import PermissionId
from domains.identity.src.value_objects.permission_name import PermissionName


class Permission:
    """Represents a system permission.

    A Permission is a Domain Entity identified by a unique PermissionId.
    Equality and hashing are based solely on the entity identity.

    Attributes:
        _id: Unique identifier.
        _name: Permission name.
        _description: Human-readable description.
    """

    def __init__(
        self,
        *,
        id: PermissionId,
        name: PermissionName,
        description: Description,
    ) -> None:
        """Initialize an existing Permission entity.

        This constructor is primarily intended for repository
        reconstruction. New permissions should be created using
        Permission.create().

        Args:
            id: Unique permission identifier.
            name: Permission name.
            description: Permission description.
        """
        self._id = id
        self._name = name
        self._description = description

    @classmethod
    def create(
        cls,
        *,
        name: PermissionName,
        description: Description,
    ) -> "Permission":
        """Create a new Permission.

        Args:
            name: Permission name.
            description: Permission description.

        Returns:
            Newly created Permission.
        """
        return cls(
            id=PermissionId.new(),
            name=name,
            description=description,
        )

    @property
    def id(self) -> PermissionId:
        """Return the permission identifier."""
        return self._id

    @property
    def name(self) -> PermissionName:
        """Return the permission name."""
        return self._name

    @property
    def description(self) -> Description:
        """Return the permission description."""
        return self._description

    def rename(self, name: PermissionName) -> None:
        """Rename the permission.

        Args:
            name: New permission name.
        """
        if self._name == name:
            return
        self._name = name

    def change_description(
        self,
        description: Description,
    ) -> None:
        """Update the permission description.

        Args:
            description: New permission description.
        """
        if self._description == description:
            return
        self._description = description

    def __eq__(self, other: object) -> bool:
        """Compare permissions by identity."""
        if not isinstance(other, Permission):
            return NotImplemented

        return self.id == other.id

    def __hash__(self) -> int:
        """Return entity hash."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer-friendly representation."""
        return (
            f"Permission("
            f"id={self.id!r}, "
            f"name={self.name!r}, "
            f"description={self.description!r})"
        )
