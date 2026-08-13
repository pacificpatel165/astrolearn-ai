"""QuizQuestion Entity."""

from __future__ import annotations

from typing import Final

from domains.assessment.src.value_objects import QuizQuestionId


class QuizQuestion:
    """Represents one multiple-choice question within a Quiz aggregate.

    An entity, not its own aggregate root — same relationship Identity's
    `Role` has to nothing above it and, more directly, the same shape
    `Permission` has to `Role` in this codebase: it has its own identity
    (`QuizQuestionId`) but is only ever reached through its owning Quiz,
    never looked up or persisted on its own.

    `correct_answer` is always the source Fact's own content, carried
    through unchanged from `GenerateQuizQuestionResult.correct_answer` —
    this entity doesn't re-derive or re-validate it, just holds it. Same
    "no LLM involved in scoring, ever" guarantee AI Intelligence's
    Batch-02 use cases already establish one layer down.
    """

    __slots__: Final = (
        "_id",
        "_question",
        "_correct_answer",
        "_distractors",
        "_source_fact_id",
    )

    def __init__(
        self,
        *,
        id: QuizQuestionId,
        question: str,
        correct_answer: str,
        distractors: list[str],
        source_fact_id: str,
    ) -> None:
        """Initialize an existing QuizQuestion."""
        self._id = id
        self._question = question
        self._correct_answer = correct_answer
        self._distractors = list(distractors)
        self._source_fact_id = source_fact_id

    @classmethod
    def create(
        cls,
        *,
        question: str,
        correct_answer: str,
        distractors: list[str],
        source_fact_id: str,
    ) -> "QuizQuestion":
        """Create a new QuizQuestion."""
        return cls(
            id=QuizQuestionId.new(),
            question=question,
            correct_answer=correct_answer,
            distractors=distractors,
            source_fact_id=source_fact_id,
        )

    @property
    def id(self) -> QuizQuestionId:
        """Return the question's identifier."""
        return self._id

    @property
    def question(self) -> str:
        """Return the question text."""
        return self._question

    @property
    def correct_answer(self) -> str:
        """Return the correct answer — always the source Fact's content."""
        return self._correct_answer

    @property
    def distractors(self) -> list[str]:
        """Return the plausible-but-wrong answer options."""
        return list(self._distractors)

    @property
    def source_fact_id(self) -> str:
        """Return the id of the Fact this question was generated from."""
        return self._source_fact_id

    def __eq__(self, other: object) -> bool:
        """Compare QuizQuestions by identity, same convention every
        entity/aggregate in this codebase follows.
        """
        if not isinstance(other, QuizQuestion):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on QuizQuestionId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"QuizQuestion(id={self.id!r}, question={self.question!r})"
