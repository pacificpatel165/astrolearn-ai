"""
Knowledge Domain Repositories.

This package holds the domain's outbound ports — dependency-inverted
interfaces to capabilities the domain needs but must not implement
itself (ADR-001), same convention `domains/identity/src/repositories/`
established.
"""

from .chunk_repository import ChunkRepository
from .document_repository import DocumentRepository
from .fact_repository import FactRepository

__all__ = [
    "ChunkRepository",
    "DocumentRepository",
    "FactRepository",
]
