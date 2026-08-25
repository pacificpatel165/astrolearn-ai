"""
AI Intelligence Domain Ports.

Outbound dependencies the domain declares and does not implement
(ADR-001) — see `llm_client.py`'s own docstring for why this package is
named `ports/` rather than `repositories/`, the convention Identity/
Knowledge use for their own (persistence-specific) outbound ports.
"""

from .embedding_client import EmbeddingClient
from .llm_client import LLMClient
from .vector_store import SearchResult, SourceType, VectorStore

__all__ = [
    "EmbeddingClient",
    "LLMClient",
    "SearchResult",
    "SourceType",
    "VectorStore",
]
