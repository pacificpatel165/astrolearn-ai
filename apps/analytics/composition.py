"""Composition Root for apps/analytics — wires real adapters together.

Deliberately not built in Batch-01, for the same reason
`apps/assessment/composition.py`'s own docstring gives: nothing real to
bind yet — only `InMemoryQuizAttemptRepository`, a test fake. Now that
`SqlAlchemyQuizAttemptRepository` (Batch B) exists, this is the one
file allowed to import concrete infrastructure classes on behalf of
Analytics's application layer. The three use cases themselves only
ever depend on `QuizAttemptRepository`, never on `infrastructure/`
directly.

Through Batch C, this domain never reached into another domain's own
composition root — recording/listing/grouping attempts took
already-computed values, nothing to look up in Knowledge or AI
Intelligence. Batch D changes that for exactly one function,
`build_get_all_students_progress`: resolving a `learner_id` to a
display email needs Identity's own `ListAllIdentities` use case, the
same "depend on the other domain's composition root, never construct
its adapters directly" pattern `apps/assessment/composition.py`
established for Knowledge/AI Intelligence. Every other `build_*`
function here is still self-contained.

`build_list_all_quiz_attempts` was built ahead of Batch D since it cost
nothing once the repository existed — `build_get_all_students_progress`
supersedes it as Batch D's actual read path (grouped by student+topic,
with an email attached), but `build_list_all_quiz_attempts` is left in
place; a future need for the raw, ungrouped list still has it ready.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from apps.identity.composition import build_list_all_identities
from infrastructure.persistence import SqlAlchemyQuizAttemptRepository

from .use_cases import (
    GetAllStudentsProgress,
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


def build_get_all_students_progress(session: Session) -> GetAllStudentsProgress:
    """Wire a fully real GetAllStudentsProgress use case for one unit of work.

    The one function in this file that reaches into another domain's
    composition root — see this module's own docstring.
    """
    return GetAllStudentsProgress(
        repository=SqlAlchemyQuizAttemptRepository(session),
        list_all_identities=build_list_all_identities(session),
    )
