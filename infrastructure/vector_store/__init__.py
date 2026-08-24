"""
Vector store infrastructure capability.

Public API — see ADR-007 (infrastructure capabilities expose a single
package-level public API; internal modules are not imported directly).
"""

from .qdrant_vector_store_client import QdrantVectorStoreClient

__all__ = [
    "QdrantVectorStoreClient",
]
