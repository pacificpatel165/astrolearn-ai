"""QuizGenerated Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.assessment.src.value_objects import QuizId


@dataclass(frozen=True, slots=True)
class QuizGenerated:
    """Published when a new Quiz is generated for a topic.

    `question_count` rather than the questions themselves — same
    "an event carries what happened, not the whole aggregate" reasoning
    Knowledge's `FactAdded` follows, and enough for a future listener
    (e.g. Analytics) to know a quiz was generated and how big it was
    without re-deriving it from the Quiz.
    """

    quiz_id: QuizId
    topic: str
    question_count: int
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
