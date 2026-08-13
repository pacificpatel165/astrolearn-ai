"""
QuizAttemptId Value Object.

Represents the unique business identifier for a QuizAttempt aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.analytics.src.exceptions import InvalidQuizAttemptIdError


@dataclass(frozen=True, slots=True)
class QuizAttemptId:
    """Represents the unique business identifier of a QuizAttempt.

    Same shape as every other domain's own Id value object (`FactId`,
    `QuizId`) — an immutable UUID wrapper.

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> "QuizAttemptId":
        """Create a new QuizAttemptId."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "QuizAttemptId":
        """Create a QuizAttemptId from a UUID string.

        Raises:
            InvalidQuizAttemptIdError: If the supplied string is not a
                valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidQuizAttemptIdError(
                f"'{value}' is not a valid QuizAttemptId."
            ) from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"QuizAttemptId('{self.value}')"
