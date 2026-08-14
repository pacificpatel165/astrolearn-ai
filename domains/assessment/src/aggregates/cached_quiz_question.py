"""CachedQuizQuestion Aggregate."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from domains.assessment.src.value_objects import CachedQuizQuestionId


class CachedQuizQuestion:
    """Represents one LLM-phrased quiz question, memoized against the
    Fact it was generated from — Assessment Batch-05 (ADR-011 point 1).

    Deliberately its own small aggregate, not a normalized
    `quiz_questions` table hung off `Quiz`. `Quiz`'s own questions stay
    embedded JSON, unchanged, by the prior design decision documented on
    `QuizModel` — a `QuizQuestion` is still only ever read/written
    through its owning `Quiz`, never queried independently. This
    aggregate exists purely as a side memoization layer: "has a question
    already been generated for Fact X" is a different question from
    "what are Quiz Y's questions", and answering it doesn't require
    touching Quiz's shape at all.

    One row per Fact (`source_fact_id` unique — enforced at the
    repository/schema level, not here): `GenerateQuiz` checks this cache
    before calling the LLM, and writes to it only after a *successful*
    real LLM generation — a no-LLM template fallback (ADR-011 point 2)
    is deliberately never cached here, so a quota outage can't
    permanently pollute future quizzes with a low-quality placeholder
    question. See `apps/assessment/use_cases/generate_quiz.py`'s own
    docstring for the full read/write sequencing.

    No domain event on creation, unlike `Quiz`/`Flashcard` — a cache
    write isn't a business-meaningful occurrence anything else in the
    system would want to react to, just an internal optimization detail.
    """

    __slots__: Final = (
        "_id",
        "_source_fact_id",
        "_question",
        "_distractors",
        "_cached_at",
    )

    def __init__(
        self,
        *,
        id: CachedQuizQuestionId,
        source_fact_id: str,
        question: str,
        distractors: list[str],
        cached_at: datetime,
    ) -> None:
        """Initialize an existing CachedQuizQuestion."""
        self._id = id
        self._source_fact_id = source_fact_id
        self._question = question
        self._distractors = list(distractors)
        self._cached_at = cached_at

    @classmethod
    def create(
        cls, *, source_fact_id: str, question: str, distractors: list[str]
    ) -> "CachedQuizQuestion":
        """Create a new CachedQuizQuestion for a just-generated question."""
        return cls(
            id=CachedQuizQuestionId.new(),
            source_fact_id=source_fact_id,
            question=question,
            distractors=distractors,
            cached_at=datetime.now(UTC),
        )

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> CachedQuizQuestionId:
        """Return the cache entry's identifier."""
        return self._id

    @property
    def source_fact_id(self) -> str:
        """Return the id of the Fact this question was generated from."""
        return self._source_fact_id

    @property
    def question(self) -> str:
        """Return the cached question text."""
        return self._question

    @property
    def distractors(self) -> list[str]:
        """Return the cached plausible-but-wrong answer options."""
        return list(self._distractors)

    @property
    def cached_at(self) -> datetime:
        """Return when this question was cached."""
        return self._cached_at

    # ------------------------------------------------------------------
    # Equality
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        """Compare CachedQuizQuestions by identity, not by value."""
        if not isinstance(other, CachedQuizQuestion):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on CachedQuizQuestionId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"CachedQuizQuestion(id={self.id!r}, "
            f"source_fact_id={self.source_fact_id!r})"
        )
