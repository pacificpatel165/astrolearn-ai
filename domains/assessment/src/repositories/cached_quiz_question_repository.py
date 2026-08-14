"""CachedQuizQuestion Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.assessment.src.aggregates.cached_quiz_question import CachedQuizQuestion


@runtime_checkable
class CachedQuizQuestionRepository(Protocol):
    """Port for persisting and looking up cached quiz questions —
    Assessment Batch-05 (ADR-011 point 1).

    Two operations, not just `save` the way `QuizRepository` started —
    the whole point of this port is the lookup (`GenerateQuiz` checks it
    before ever calling the LLM), so both are needed from this port's
    first batch, unlike `QuizRepository`'s own "add reads when something
    asks for one" history.
    """

    def find_by_source_fact_id(self, source_fact_id: str) -> CachedQuizQuestion | None:
        """Return the cached question for a Fact, or None if nothing has
        been cached for it yet.
        """
        ...

    def save(self, cached_question: CachedQuizQuestion) -> None:
        """Persist a newly cached question.

        Callers are expected to have already checked
        `find_by_source_fact_id` returned None for this Fact — this
        method does not itself enforce the one-row-per-Fact rule at the
        domain layer; the real adapter's schema does (`source_fact_id`
        unique).
        """
        ...
