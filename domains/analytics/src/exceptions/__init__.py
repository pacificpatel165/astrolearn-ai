"""
Analytics Domain Exceptions.
"""

from .analytics_exceptions import AnalyticsDomainError
from .invalid_quiz_attempt import InvalidQuizAttemptError
from .invalid_quiz_attempt_id import InvalidQuizAttemptIdError

__all__ = [
    "AnalyticsDomainError",
    "InvalidQuizAttemptError",
    "InvalidQuizAttemptIdError",
]
