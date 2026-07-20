"""Description Value Object."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from domains.identity.src.exceptions.invalid_description_error import (
    InvalidDescriptionError,
)


@dataclass(frozen=True, slots=True)
class Description:
    """Represents a human-readable description.

    A Description is an immutable Value Object shared across the domain.
    It normalizes whitespace and enforces a maximum length.

    Attributes:
        value: Normalized description text.
    """

    value: str

    MAX_DESCRIPTION_LENGTH: ClassVar[int] = 500

    @classmethod
    def from_string(cls, value: str | None) -> "Description":
        """Create a Description from raw input.

        Args:
            value: Raw description text.

        Returns:
            A normalized Description.

        Raises:
            InvalidDescriptionError:
                If the description exceeds the maximum length.
        """
        if value is None:
            value = ""
        elif not isinstance(value, str):
            raise InvalidDescriptionError("Description must be a string or None.")

        value = value.strip()

        if len(value) > cls.MAX_DESCRIPTION_LENGTH:
            raise InvalidDescriptionError(
                f"Description cannot exceed {cls.MAX_DESCRIPTION_LENGTH} characters."
            )

        return cls(value=value)

    def __str__(self) -> str:
        """Return the description text."""
        return self.value

    def __repr__(self) -> str:
        """Return developer-friendly representation."""
        return f"Description(value='{self.value}')"
