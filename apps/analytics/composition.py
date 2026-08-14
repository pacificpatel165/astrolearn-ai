"""Composition Root for apps/analytics — wires real adapters together.

Deliberately not built in Batch-01, for the same reason
`apps/assessment/composition.py`'s own docstring gives: nothing real to
bind yet — only `InMemoryQuizAttemptRepository`, a test fake. Now that
`SqlAlchemyQuizAttemptRepository` (Batch B) exists, this is the one
file allowed to import concrete infrastructure classes on behalf of
Analytics's application layer. The three use cases themselves only
ever depend on `QuizAttemptRepository`, never on `infrastructure/`
directly.

Unlike `apps/assessment/composition.py`, this domain never reaches into
another domain's own composition root — recording/listing attempts
takes already-computed values, nothing to look up in Knowledge or AI
Intelligence (see `apps/analytics/__init__.py`'s own docstring).
`build_list_all_quiz_attempts` is built now even though its HTTP
endpoint is Batch D's (deferred) job — same "the repository already has
the method, wiring it costs nothing" reasoning Knowledge's own
`find_all_topics` was wired ahead of the endpoint that first used it.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from infrastructure.persistence import SqlAlchemyQuizAttemptRepository

from .use_cases import (
    GetMyProgressByTopic,
    ListAllQuizAttempts,
    ListMyQuizAttempts,
    RecordQuizAttempt,
)


def build_record_quiz_attempt(session: Session) -> RecordQuizAttempt:
    """Wire a fully real RecordQuizAttempt use case for one unit of work."""
    return RecordQuizAttempt(repository=SqlAlchemyQuizAttemptRepository(session))


def build_list_my_quiz_attempts(session: Session) -> ListMyQuizAttempts:
    """Wire a fully real ListMyQuizAttempts use case for one unit of work."""
    return ListMyQuizAttempts(repository=SqlAlchemyQuizAttemptRepository(session))


def build_list_all_quiz_attempts(session: Session) -> ListAllQuizAttempts:
    """Wire a fully real ListAllQuizAttempts use case for one unit of work.

    Not reachable through any HTTP endpoint yet — Batch D (Admin
    Analytics tab) is deferred to the end of the project — but wired
    ahead of time since it costs nothing once the repository exists.
    """
    return ListAllQuizAttempts(repository=SqlAlchemyQuizAttemptRepository(session))


def build_get_my_progress_by_topic(session: Session) -> GetMyProgressByTopic:
    """Wire a fully real GetMyProgressByTopic use case for one unit of work."""
    return GetMyProgressByTopic(repository=SqlAlchemyQuizAttemptRepository(session))
