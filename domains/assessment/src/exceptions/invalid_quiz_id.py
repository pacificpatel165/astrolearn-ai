"""InvalidQuizIdError."""

from __future__ import annotations

from .assessment_exceptions import AssessmentDomainError


class InvalidQuizIdError(AssessmentDomainError):
    """Raised when a QuizId is constructed from an invalid UUID string."""
