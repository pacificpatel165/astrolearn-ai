"""InvalidQuizQuestionIdError."""

from __future__ import annotations

from .assessment_exceptions import AssessmentDomainError


class InvalidQuizQuestionIdError(AssessmentDomainError):
    """Raised when a QuizQuestionId is constructed from an invalid UUID
    string.
    """
