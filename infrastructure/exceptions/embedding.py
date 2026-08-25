"""Embedding related exceptions."""

from __future__ import annotations

from .base import InfrastructureException


class EmbeddingException(InfrastructureException):
    """Raised when the embedding model fails to produce a vector for a
    given piece of text, for any reason (model load failure, malformed
    input, out-of-memory) — same "crude on purpose, one exception per
    failure mode" discipline `LLMProviderError`/`ExtractionException`
    already follow.
    """
