"""Extraction related exceptions."""

from __future__ import annotations

from .base import InfrastructureException


class ExtractionException(InfrastructureException):
    """Raised when a Document's raw bytes cannot be parsed for its
    declared format at all (e.g. bytes that aren't a valid PDF) —
    distinct from a valid-but-empty extraction result, which is not an
    error at this layer (see `DocumentExtractor`'s own docstring).
    """
