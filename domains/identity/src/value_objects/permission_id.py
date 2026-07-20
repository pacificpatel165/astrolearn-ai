"""
Permission Identifier Value Object.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.identity.src.exceptions import InvalidPermissionIdError


@dataclass(frozen=True, slots=True)
class PermissionId:
    """Represents the unique identifier of a Permission."""

    value: UUID

    @classmethod
    def new(cls) -> "PermissionId":
        """Create a new Permission identifier."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "PermissionId":
        """Create a PermissionId from a UUID string."""
        if not isinstance(value, str):
            raise InvalidPermissionIdError("Permission ID must be a string.")

        try:
            return cls(UUID(value.strip()))
        except (ValueError, AttributeError) as exc:
            raise InvalidPermissionIdError(
                f"Invalid Permission ID: '{value}'."
            ) from exc

    def __str__(self) -> str:
        """Return the UUID string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Return the developer representation."""
        return f"{self.__class__.__name__}(value='{self.value}')"
