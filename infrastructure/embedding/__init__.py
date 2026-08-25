"""
Embedding infrastructure capability.

Public API — see ADR-007 (infrastructure capabilities expose a single
package-level public API; internal modules are not imported directly).
"""

from .sentence_transformers_embedding_client import SentenceTransformersEmbeddingClient

__all__ = [
    "SentenceTransformersEmbeddingClient",
]
