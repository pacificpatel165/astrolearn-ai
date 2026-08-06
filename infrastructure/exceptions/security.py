"""
Security related exceptions.
"""

from .base import InfrastructureException


class SecurityException(InfrastructureException):
    """
    Raised when a security operation (e.g., password hashing) fails.
    """

    pass
