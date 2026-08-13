"""InvalidQuizAttemptIdError."""

from __future__ import annotations

from .analytics_exceptions import AnalyticsDomainError


class InvalidQuizAttemptIdError(AnalyticsDomainError):
    """Raised when a QuizAttemptId is constructed from an invalid UUID
    string.
    """
