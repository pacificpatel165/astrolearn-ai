"""Quiz Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.assessment.src.aggregates.quiz import Quiz


@runtime_checkable
class QuizRepository(Protocol):
    """Port for persisting Quiz aggregates.

    Same reasoning as Knowledge's `FactRepository`: the domain's
    declared persistence contract, satisfied structurally by whatever
    adapter exists (an in-memory fake for tests, Batch-01; a real
    `SqlAlchemyQuizRepository`, deferred to a future batch — same
    sequencing Knowledge's own `FactRepository` followed from Batch-01
    to Batch-02).

    One operation, not `save`+`find_all`/`find_by_topic` the way
    `FactRepository` has from its own Batch-01 — nothing yet needs to
    read a Quiz back (no "list my quizzes" GUI/API exists this batch);
    add read methods the day a real use case needs one, same "add it
    when something asks for it" discipline every repository port in
    this codebase follows.
    """

    def save(self, quiz: Quiz) -> None:
        """Persist a new Quiz."""
        ...
