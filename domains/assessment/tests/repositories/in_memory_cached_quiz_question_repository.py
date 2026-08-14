"""In-memory fake implementing CachedQuizQuestionRepository, for tests
only.
"""

from __future__ import annotations

from domains.assessment.src.aggregates.cached_quiz_question import CachedQuizQuestion


class InMemoryCachedQuizQuestionRepository:
    """Dictionary-backed stand-in for the CachedQuizQuestionRepository
    port, keyed by `source_fact_id` — mirrors the real adapter's unique
    constraint.
    """

    def __init__(self) -> None:
        self._cached_questions: dict[str, CachedQuizQuestion] = {}

    def find_by_source_fact_id(self, source_fact_id: str) -> CachedQuizQuestion | None:
        """Return the cached question for a Fact, or None."""
        return self._cached_questions.get(source_fact_id)

    def save(self, cached_question: CachedQuizQuestion) -> None:
        """Persist a newly cached question."""
        self._cached_questions[cached_question.source_fact_id] = cached_question
