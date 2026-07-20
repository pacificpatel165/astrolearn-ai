"""
Email Value Object.

Represents a validated email address within the Identity domain.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from domains.identity.src.exceptions import InvalidEmailError


_EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
)


@dataclass(frozen=True, slots=True)
class Email:
    """Represents a validated email address.

    The Email is an immutable Value Object that encapsulates
    validation and normalization of an email address.

    Attributes:
        value: The normalized email address.
    """

    value: str

    @classmethod
    def from_string(cls, value: str) -> "Email":
        """Create an Email from a string.

        The supplied email address is normalized by trimming leading
        and trailing whitespace and converting it to lowercase before
        validation.

        Args:
            value: Email address.

        Returns:
            A validated Email instance.

        Raises:
            InvalidEmailError:
                If the supplied value is not a valid email address.
        """
        if not isinstance(value, str):
            raise InvalidEmailError("Email must be a string.")

        normalized = value.strip().lower()

        if not normalized:
            raise InvalidEmailError("Email cannot be empty.")

        if not _EMAIL_PATTERN.fullmatch(normalized):
            raise InvalidEmailError(
                f"'{value}' is not a valid email address."
            )

        return cls(normalized)

    def __str__(self) -> str:
        """Return the email address as a string."""
        return self.value

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"Email('{self.value}')"