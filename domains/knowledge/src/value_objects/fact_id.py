"""
FactId Value Object.

Represents the unique business identifier for a Fact aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.knowledge.src.exceptions import InvalidFactIdError


@dataclass(frozen=True, slots=True)
class FactId:
    """Represents the unique business identifier of a Fact.

    Same shape as Identity's `IdentityId` — an immutable wrapper around a
    UUID, giving the rest of the domain a type-safe identifier instead of
    a bare `UUID`/`str` that could be mixed up with any other id.

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> "FactId":
        """Create a new FactId."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "FactId":
        """Create a FactId from a UUID string.

        Raises:
            InvalidFactIdError: If the supplied string is not a valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidFactIdError(f"'{value}' is not a valid FactId.") from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"FactId('{self.value}')"
