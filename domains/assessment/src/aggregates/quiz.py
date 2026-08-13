"""Quiz Aggregate."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from domains.assessment.src.entities import QuizQuestion
from domains.assessment.src.events import DomainEvent, QuizGenerated
from domains.assessment.src.exceptions import QuizMustHaveAtLeastOneQuestionError
from domains.assessment.src.value_objects import QuizId


class Quiz:
    """Represents the Quiz aggregate root — one multi-question quiz
    generated for a single Topic.

    Batch-01's confirmed design (Prashant, 2026-08-13): Quiz is one
    aggregate holding many `QuizQuestion` entities, *not* symmetric with
    Flashcard (many independent single-card aggregates, see
    `Flashcard`'s own docstring) — mirrored on how `Topic` is already
    just a tag on `Fact` in Knowledge, not its own aggregate. A quiz is
    naturally one thing a learner takes and gets scored on as a whole;
    a flashcard is naturally one independent card a learner reviews on
    its own. The two study formats don't need matching shapes just for
    symmetry's sake.
    """

    __slots__: Final = (
        "_id",
        "_topic",
        "_questions",
        "_created_at",
        "_domain_events",
    )

    def __init__(
        self,
        *,
        id: QuizId,
        topic: str,
        questions: list[QuizQuestion],
        created_at: datetime,
    ) -> None:
        """Initialize an existing Quiz.

        Raises:
            QuizMustHaveAtLeastOneQuestionError: If `questions` is empty.
        """
        if not questions:
            raise QuizMustHaveAtLeastOneQuestionError(
                "Quiz must have at least one question."
            )

        self._id = id
        self._topic = topic
        self._questions = list(questions)
        self._created_at = created_at
        self._domain_events: list[DomainEvent] = []

    @classmethod
    def create(cls, *, topic: str, questions: list[QuizQuestion]) -> "Quiz":
        """Create a new Quiz and record the QuizGenerated event.

        Raises:
            QuizMustHaveAtLeastOneQuestionError: If `questions` is empty
                — e.g. every Fact in the topic failed generation (see
                `apps/assessment/use_cases/generate_quiz.py`'s own
                best-effort handling of that case).
        """
        quiz = cls(
            id=QuizId.new(),
            topic=topic,
            questions=questions,
            created_at=datetime.now(UTC),
        )

        quiz._record_event(
            QuizGenerated(
                quiz_id=quiz.id,
                topic=quiz.topic,
                question_count=len(quiz.questions),
            )
        )

        return quiz

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> QuizId:
        """Return the quiz's identifier."""
        return self._id

    @property
    def topic(self) -> str:
        """Return the topic this quiz was generated for."""
        return self._topic

    @property
    def questions(self) -> list[QuizQuestion]:
        """Return the quiz's questions, in generation order."""
        return list(self._questions)

    @property
    def created_at(self) -> datetime:
        """Return when this quiz was generated."""
        return self._created_at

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
        """Compare Quizzes by identity, not by value."""
        if not isinstance(other, Quiz):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on QuizId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"Quiz(id={self.id!r}, topic={self.topic!r}, "
            f"question_count={len(self._questions)})"
        )
