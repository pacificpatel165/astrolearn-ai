"""
QuizId Value Object.

Represents the unique business identifier for a Quiz aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.assessment.src.exceptions import InvalidQuizIdError


@dataclass(frozen=True, slots=True)
class QuizId:
    """Represents the unique business identifier of a Quiz.

    Same shape as Knowledge's `FactId` — an immutable wrapper around a
    UUID, giving the rest of the domain a type-safe identifier instead of
    a bare `UUID`/`str` that could be mixed up with any other id.

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> "QuizId":
        """Create a new QuizId."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "QuizId":
        """Create a QuizId from a UUID string.

        Raises:
            InvalidQuizIdError: If the supplied string is not a valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidQuizIdError(f"'{value}' is not a valid QuizId.") from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"QuizId('{self.value}')"
