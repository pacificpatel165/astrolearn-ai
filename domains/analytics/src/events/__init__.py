"""
Analytics Domain Events.
"""

from .domain_event import DomainEvent
from .quiz_attempt_recorded import QuizAttemptRecorded

__all__ = [
    "DomainEvent",
    "QuizAttemptRecorded",
]
