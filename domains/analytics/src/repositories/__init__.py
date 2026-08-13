"""
Analytics Domain Repositories.

This package holds the domain's outbound port — dependency-inverted
interface to a capability the domain needs but must not implement
itself (ADR-001), same convention every other domain's
`domains/*/src/repositories/` established.
"""

from .quiz_attempt_repository import QuizAttemptRepository

__all__ = [
    "QuizAttemptRepository",
]
