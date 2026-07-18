"""
Persistence related exceptions.
"""

from .base import InfrastructureException


class PersistenceException(InfrastructureException):
    """
    Raised when persistence operations fail.
    """

    pass
