"""
Configuration related exceptions.
"""

from .base import InfrastructureException


class ConfigurationException(InfrastructureException):
    """
    Raised when configuration loading or validation fails.
    """

    pass
