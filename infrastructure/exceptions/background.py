"""
Background processing (Celery) related exceptions.
"""

from .base import InfrastructureException


class BackgroundException(InfrastructureException):
    """
    Raised when background processing setup or broker connectivity fails.
    """

    pass
