"""InvalidCachedFlashcardFrontIdError."""

from __future__ import annotations

from .assessment_exceptions import AssessmentDomainError


class InvalidCachedFlashcardFrontIdError(AssessmentDomainError):
    """Raised when a CachedFlashcardFrontId is constructed from an
    invalid UUID string.
    """
