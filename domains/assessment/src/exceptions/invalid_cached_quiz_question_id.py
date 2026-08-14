"""InvalidCachedQuizQuestionIdError."""

from __future__ import annotations

from .assessment_exceptions import AssessmentDomainError


class InvalidCachedQuizQuestionIdError(AssessmentDomainError):
    """Raised when a CachedQuizQuestionId is constructed from an invalid
    UUID string.
    """
