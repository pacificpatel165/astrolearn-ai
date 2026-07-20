"""
Role Identifier Value Object.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.identity.src.exceptions import InvalidRoleIdError


@dataclass(frozen=True, slots=True)
class RoleId:
    """Represents the unique identifier of a Role."""

    value: UUID

    @classmethod
    def new(cls) -> "RoleId":
        """Create a new Role identifier."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "RoleId":
        """Create a RoleId from a UUID string."""
        if not isinstance(value, str):
            raise InvalidRoleIdError("Role ID must be a string.")

        try:
            return cls(UUID(value.strip()))
        except (ValueError, AttributeError) as exc:
            raise InvalidRoleIdError(f"Invalid Role ID: '{value}'.") from exc

    def __str__(self) -> str:
        """Return the UUID string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Return the developer representation."""
        return f"{self.__class__.__name__}(value='{self.value}')"
