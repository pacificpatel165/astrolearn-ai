"""
Vector store (Qdrant) related exceptions.
"""

from .base import InfrastructureException


class VectorStoreException(InfrastructureException):
    """
    Raised when vector store operations (collection checks, upsert, search) fail.
    """

    pass
