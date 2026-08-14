"""QuizAttempt Aggregate."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from domains.analytics.src.events import DomainEvent, QuizAttemptRecorded
from domains.analytics.src.exceptions import InvalidQuizAttemptError
from domains.analytics.src.value_objects import QuizAttemptId


class QuizAttempt:
    """Represents the QuizAttempt aggregate root — one record of a
    learner completing one Quiz: how many questions it had, how many
    they got right.

    Deliberately small, same "smallest real vertical slice" reasoning
    every domain's own first aggregate has followed (`Fact`, `Quiz`):
    no per-question answer breakdown persisted (the learner already saw
    immediate right/wrong feedback in the GUI at attempt time — this
    aggregate exists for *later* reporting, not to replay the attempt
    question-by-question), no revision/retake linkage. `learner_id`/
    `quiz_id` are plain opaque strings, not `IdentityId`/`QuizId` —
    Analytics has no dependency on Identity's or Assessment's domain
    layers, same boundary `Flashcard.source_fact_id: str` already keeps
    for Knowledge.
    """

    __slots__: Final = (
        "_id",
        "_learner_id",
        "_quiz_id",
        "_topic",
        "_total_questions",
        "_correct_count",
        "_completed_at",
        "_domain_events",
    )

    def __init__(
        self,
        *,
        id: QuizAttemptId,
        learner_id: str,
        quiz_id: str,
        topic: str,
        total_questions: int,
        correct_count: int,
        completed_at: datetime,
    ) -> None:
        """Initialize an existing QuizAttempt.

        Raises:
            InvalidQuizAttemptError: If `total_questions` isn't
                positive, or `correct_count` is outside
                `[0, total_questions]`.
        """
        if total_questions < 1:
            raise InvalidQuizAttemptError("total_questions must be at least 1.")

        if not (0 <= correct_count <= total_questions):
            raise InvalidQuizAttemptError(
                "correct_count must be between 0 and total_questions."
            )

        self._id = id
        self._learner_id = learner_id
        self._quiz_id = quiz_id
        self._topic = topic
        self._total_questions = total_questions
        self._correct_count = correct_count
        self._completed_at = completed_at
        self._domain_events: list[DomainEvent] = []

    @classmethod
    def create(
        cls,
        *,
        learner_id: str,
        quiz_id: str,
        topic: str,
        total_questions: int,
        correct_count: int,
    ) -> "QuizAttempt":
        """Record a new QuizAttempt and record the QuizAttemptRecorded
        event.
        """
        attempt = cls(
            id=QuizAttemptId.new(),
            learner_id=learner_id,
            quiz_id=quiz_id,
            topic=topic,
            total_questions=total_questions,
            correct_count=correct_count,
            completed_at=datetime.now(UTC),
        )

        attempt._record_event(
            QuizAttemptRecorded(
                attempt_id=attempt.id,
                learner_id=attempt.learner_id,
                quiz_id=attempt.quiz_id,
                topic=attempt.topic,
                correct_count=attempt.correct_count,
                total_questions=attempt.total_questions,
            )
        )

        return attempt

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> QuizAttemptId:
        """Return the attempt's identifier."""
        return self._id

    @property
    def learner_id(self) -> str:
        """Return the id of the learner who took the Quiz."""
        return self._learner_id

    @property
    def quiz_id(self) -> str:
        """Return the id of the Quiz attempted."""
        return self._quiz_id

    @property
    def topic(self) -> str:
        """Return the topic the attempted Quiz was generated for."""
        return self._topic

    @property
    def total_questions(self) -> int:
        """Return how many questions the Quiz had."""
        return self._total_questions

    @property
    def correct_count(self) -> int:
        """Return how many the learner answered correctly."""
        return self._correct_count

    @property
    def score_percentage(self) -> float:
        """Return the score as a percentage, rounded to the nearest
        whole number.

        Computed, not stored — always derivable from
        `correct_count`/`total_questions`, so persisting it separately
        would just be a value that could drift from its own source.
        """
        return round((self._correct_count / self._total_questions) * 100)

    @property
    def completed_at(self) -> datetime:
        """Return when this attempt was recorded."""
        return self._completed_at

    # Batch B (Prashant, 2026-08-14): 80% is the confirmed pass
    # threshold, a plain module constant rather than something
    # configurable per-Quiz/per-topic — nothing in this project asks for
    # a variable threshold yet, and a hardcoded, documented rule is
    # easier to reason about than a knob nothing turns.
    _PASS_THRESHOLD: Final = 80

    @property
    def passed(self) -> bool:
        """Return whether this attempt counts as a pass — `score_percentage`
        at or above the 80% threshold Prashant confirmed. Computed, same
        as `score_percentage` itself, for the same drift-proofing reason.
        """
        return self.score_percentage >= self._PASS_THRESHOLD

    # ------------------------------------------------------------------
    # Domain events
    # ------------------------------------------------------------------

    def _record_event(self, event: DomainEvent) -> None:
        """Record a domain event produced by this aggregate."""
        self._domain_events.append(event)

    def pull_domain_events(self) -> list[DomainEvent]:
        """Return and clear all domain events recorded since the last pull."""
        events = self._domain_events
        self._domain_events = []
        return events

    # ------------------------------------------------------------------
    # Equality
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        """Compare QuizAttempts by identity, not by value."""
        if not isinstance(other, QuizAttempt):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on QuizAttemptId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"QuizAttempt(id={self.id!r}, learner_id={self.learner_id!r}, "
            f"score={self.correct_count}/{self.total_questions})"
        )
