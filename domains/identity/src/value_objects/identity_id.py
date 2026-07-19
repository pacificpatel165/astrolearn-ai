"""
IdentityId Value Object.

Represents the unique business identifier for an Identity aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.identity.src.exceptions import InvalidIdentityIdError


@dataclass(frozen=True, slots=True)
class IdentityId:
    """Represents the unique business identifier of an Identity.

    The IdentityId is an immutable Value Object that wraps a UUID while
    exposing a domain-specific type to the rest of the application.

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> "IdentityId":
        """Create a new IdentityId.

        Returns:
            A newly generated IdentityId.
        """
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "IdentityId":
        """Create an IdentityId from a UUID string.

        Args:
            value: UUID string representation.

        Returns:
            A validated IdentityId instance.

        Raises:
            InvalidIdentityIdError:
                If the supplied string is not a valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidIdentityIdError(
                f"'{value}' is not a valid IdentityId."
            ) from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"IdentityId('{self.value}')"
