"""
QuizQuestionId Value Object.

Represents the unique business identifier for a QuizQuestion entity —
one question within a Quiz aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.assessment.src.exceptions import InvalidQuizQuestionIdError


@dataclass(frozen=True, slots=True)
class QuizQuestionId:
    """Represents the unique business identifier of a QuizQuestion.

    Same shape as `QuizId`/`FactId` — an immutable UUID wrapper. Needed
    even though a QuizQuestion never exists outside its Quiz (it's an
    entity, not its own aggregate root): each question still needs a
    stable identity of its own, e.g. so a future "which question did the
    learner get wrong" answer can reference one question within the
    Quiz without relying on list position.

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> "QuizQuestionId":
        """Create a new QuizQuestionId."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "QuizQuestionId":
        """Create a QuizQuestionId from a UUID string.

        Raises:
            InvalidQuizQuestionIdError: If the supplied string is not a
                valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidQuizQuestionIdError(
                f"'{value}' is not a valid QuizQuestionId."
            ) from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"QuizQuestionId('{self.value}')"
