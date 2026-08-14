"""
CachedFlashcardFrontId Value Object.

Represents the unique business identifier for a CachedFlashcardFront
aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.assessment.src.exceptions import InvalidCachedFlashcardFrontIdError


@dataclass(frozen=True, slots=True)
class CachedFlashcardFrontId:
    """Represents the unique business identifier of a
    CachedFlashcardFront.

    Same shape as `QuizId`/`FlashcardId` — an immutable UUID wrapper.

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> "CachedFlashcardFrontId":
        """Create a new CachedFlashcardFrontId."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "CachedFlashcardFrontId":
        """Create a CachedFlashcardFrontId from a UUID string.

        Raises:
            InvalidCachedFlashcardFrontIdError: If the supplied string
                is not a valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidCachedFlashcardFrontIdError(
                f"'{value}' is not a valid CachedFlashcardFrontId."
            ) from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"CachedFlashcardFrontId('{self.value}')"
