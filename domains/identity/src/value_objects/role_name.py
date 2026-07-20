"""
Role Name Value Object.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from domains.identity.src.exceptions import InvalidRoleNameError


@dataclass(frozen=True, slots=True)
class RoleName:
    """Represents the name of a Role."""

    MAX_LENGTH: ClassVar[int] = 100
    value: str

    @classmethod
    def from_string(cls, value: str) -> "RoleName":
        """Create a RoleName from a string."""
        if not isinstance(value, str):
            raise InvalidRoleNameError("Role name must be a string.")

        value = value.strip()

        if not value:
            raise InvalidRoleNameError("Role name cannot be empty.")

        if len(value) > cls.MAX_LENGTH:
            raise InvalidRoleNameError(
                f"Role name cannot exceed {cls.MAX_LENGTH} characters."
            )

        return cls(value)

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(value='{self.value}')"
