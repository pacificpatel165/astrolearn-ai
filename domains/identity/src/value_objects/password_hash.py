"""
Password Hash Value Object.

Represents a hashed password for an Identity aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.exceptions import InvalidPasswordHashError


@dataclass(frozen=True, slots=True)
class PasswordHash:
    """Represents a hashed password.

    The value must be a non-empty string. This value object stores only the
    hashed password and never the plaintext password.
    """

    value: str

    @classmethod
    def from_string(cls, value: str) -> "PasswordHash":
        """Create a PasswordHash from a string.

        Args:
            value:
                The hashed password.

        Returns:
            A PasswordHash instance.

        Raises:
            InvalidPasswordHashError:
                If the hash is invalid.
        """
        if not isinstance(value, str):
            raise InvalidPasswordHashError(
                "Password hash must be a string."
            )

        password_hash = value.strip()

        if not password_hash:
            raise InvalidPasswordHashError(
                "Password hash cannot be empty."
            )

        return cls(password_hash)

    def __str__(self) -> str:
        """Return the password hash."""
        return self.value

    def __repr__(self) -> str:
        """Return the developer representation."""
        return (
            f"{self.__class__.__name__}"
            f"(value='{self.value}')"
        )