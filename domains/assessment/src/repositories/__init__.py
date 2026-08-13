"""
Assessment Domain Repositories.

This package holds the domain's outbound ports — dependency-inverted
interfaces to capabilities the domain needs but must not implement
itself (ADR-001), same convention `domains/knowledge/src/repositories/`
established.
"""

from .flashcard_repository import FlashcardRepository
from .quiz_repository import QuizRepository

__all__ = [
    "FlashcardRepository",
    "QuizRepository",
]
