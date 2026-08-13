"""InvalidFlashcardIdError."""

from __future__ import annotations

from .assessment_exceptions import AssessmentDomainError


class InvalidFlashcardIdError(AssessmentDomainError):
    """Raised when a FlashcardId is constructed from an invalid UUID
    string.
    """
