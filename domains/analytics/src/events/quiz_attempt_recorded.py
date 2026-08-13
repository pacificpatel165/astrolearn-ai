"""QuizAttemptRecorded Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.analytics.src.value_objects import QuizAttemptId


@dataclass(frozen=True, slots=True)
class QuizAttemptRecorded:
    """Published when a learner's Quiz attempt is recorded."""

    attempt_id: QuizAttemptId
    learner_id: str
    quiz_id: str
    topic: str
    correct_count: int
    total_questions: int
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
