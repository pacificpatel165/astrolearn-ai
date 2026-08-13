"""InvalidQuizAttemptError."""

from __future__ import annotations

from .analytics_exceptions import AnalyticsDomainError


class InvalidQuizAttemptError(AnalyticsDomainError):
    """Raised when a QuizAttempt is constructed with an impossible
    result — zero/negative `total_questions`, or `correct_count`
    outside `[0, total_questions]`.
    """
