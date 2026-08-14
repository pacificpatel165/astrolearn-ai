"""
CachedQuizQuestionId Value Object.

Represents the unique business identifier for a CachedQuizQuestion
aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.assessment.src.exceptions import InvalidCachedQuizQuestionIdError


@dataclass(frozen=True, slots=True)
class CachedQuizQuestionId:
    """Represents the unique business identifier of a CachedQuizQuestion.

    Same shape as `QuizId`/`FlashcardId` — an immutable UUID wrapper.

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> "CachedQuizQuestionId":
        """Create a new CachedQuizQuestionId."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "CachedQuizQuestionId":
        """Create a CachedQuizQuestionId from a UUID string.

        Raises:
            InvalidCachedQuizQuestionIdError: If the supplied string is
                not a valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidCachedQuizQuestionIdError(
                f"'{value}' is not a valid CachedQuizQuestionId."
            ) from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"CachedQuizQuestionId('{self.value}')"
