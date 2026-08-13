"""
FlashcardId Value Object.

Represents the unique business identifier for a Flashcard aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.assessment.src.exceptions import InvalidFlashcardIdError


@dataclass(frozen=True, slots=True)
class FlashcardId:
    """Represents the unique business identifier of a Flashcard.

    Same shape as `QuizId`/`FactId` — an immutable UUID wrapper.

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> "FlashcardId":
        """Create a new FlashcardId."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "FlashcardId":
        """Create a FlashcardId from a UUID string.

        Raises:
            InvalidFlashcardIdError: If the supplied string is not a
                valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidFlashcardIdError(
                f"'{value}' is not a valid FlashcardId."
            ) from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"FlashcardId('{self.value}')"
