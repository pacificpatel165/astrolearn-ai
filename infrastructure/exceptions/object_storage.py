"""
Object storage (MinIO) related exceptions.
"""

from .base import InfrastructureException


class ObjectStorageException(InfrastructureException):
    """
    Raised when object storage operations (bucket checks, put/get) fail.
    """

    pass
