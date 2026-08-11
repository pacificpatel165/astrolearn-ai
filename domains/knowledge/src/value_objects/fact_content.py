"""
FactContent Value Object.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from domains.knowledge.src.exceptions import InvalidFactContentError


@dataclass(frozen=True, slots=True)
class FactContent:
    """Represents the text of a single, self-contained piece of
    astronomy knowledge — e.g. "Mars has two moons: Phobos and Deimos".

    A generous max length (short answer/flashcard-sized, not a full
    article — that's a Document, a different, not-yet-built concept):
    this domain's whole point is discrete facts, not long-form content.
    500 characters comfortably fits several sentences without being long
    enough to smuggle in a whole article via one Fact.
    """

    MAX_LENGTH: ClassVar[int] = 500
    value: str

    @classmethod
    def from_string(cls, value: str) -> "FactContent":
        """Create a FactContent from raw input.

        Raises:
            InvalidFactContentError:
                If empty (after stripping) or over MAX_LENGTH.
        """
        if not isinstance(value, str):
            raise InvalidFactContentError("Fact content must be a string.")

        value = value.strip()

        if not value:
            raise InvalidFactContentError("Fact content cannot be empty.")

        if len(value) > cls.MAX_LENGTH:
            raise InvalidFactContentError(
                f"Fact content cannot exceed {cls.MAX_LENGTH} characters."
            )

        return cls(value)

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"FactContent(value='{self.value}')"
