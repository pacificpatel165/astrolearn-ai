"""
Permission Name Value Object.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from domains.identity.src.exceptions import InvalidPermissionNameError


@dataclass(frozen=True, slots=True)
class PermissionName:
    """Represents the name of a Permission."""

    MAX_LENGTH: ClassVar[int] = 100

    value: str

    @classmethod
    def from_string(cls, value: str) -> "PermissionName":
        """Create a PermissionName from a string."""
        if not isinstance(value, str):
            raise InvalidPermissionNameError("Permission name must be a string.")

        value = value.strip()

        if not value:
            raise InvalidPermissionNameError("Permission name cannot be empty.")

        if len(value) > cls.MAX_LENGTH:
            raise InvalidPermissionNameError(
                f"Permission name cannot exceed {cls.MAX_LENGTH} characters."
            )

        return cls(value)

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(value='{self.value}')"
