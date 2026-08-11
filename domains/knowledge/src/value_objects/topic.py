"""
Topic Value Object.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from domains.knowledge.src.exceptions import InvalidTopicError


@dataclass(frozen=True, slots=True)
class Topic:
    """Represents the flat organizational tag a Fact is grouped under —
    e.g. "Mars", "Solar System", "Black Holes".

    Free text, not a closed enum or a hierarchical entity: deliberately
    the minimal amount of organization that keeps a growing list of
    Facts browsable, without committing to a Topic *aggregate* (a
    manage-able catalog with its own lifecycle) ahead of a real use case
    that needs one — same "don't build it until something asks for it"
    stance `RoleName` took at the equivalent point in the Identity
    Domain.
    """

    MAX_LENGTH: ClassVar[int] = 100
    value: str

    @classmethod
    def from_string(cls, value: str) -> "Topic":
        """Create a Topic from raw input.

        Raises:
            InvalidTopicError: If empty (after stripping) or over MAX_LENGTH.
        """
        if not isinstance(value, str):
            raise InvalidTopicError("Topic must be a string.")

        value = value.strip()

        if not value:
            raise InvalidTopicError("Topic cannot be empty.")

        if len(value) > cls.MAX_LENGTH:
            raise InvalidTopicError(f"Topic cannot exceed {cls.MAX_LENGTH} characters.")

        return cls(value)

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"Topic(value='{self.value}')"
