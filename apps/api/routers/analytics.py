"""Analytics (QuizAttempt) HTTP endpoints — Batch B.

Access: open to any authenticated identity, not Admin-only — recording
your own completed quiz is a learner-facing action, same rule
Assessment's `POST /assessments/quiz`/`/flashcards` already use. The
recording learner is always the caller's own resolved identity
(`get_current_identity`), never a client-supplied value — see
`RecordQuizAttemptRequestSchema`'s own docstring for why.

`InvalidQuizAttemptError` (raised when `total_questions`/`correct_count`
fail the aggregate's own invariants — reachable here if a client sends
`correct_count` above `total_questions`, since `Field(ge=0)` alone can't
catch a cross-field violation) is mapped in `errors.py`, registered in
`main.py`.

Only `POST /analytics/quiz-attempts` exists this batch. `GET
/analytics/quiz-attempts/me` (a student's own history) is Batch C's job
(the Progress tab needs a per-topic rollup, not a raw list — see
`docs/development/MASTER_PROGRESS.md`'s Batch C plan). The Admin-facing
`GET /analytics/quiz-attempts` is Batch D, deferred to the end of the
project.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from apps.analytics.composition import build_record_quiz_attempt
from apps.analytics.use_cases import RecordQuizAttemptRequest
from domains.identity.src.aggregates import Identity

from ..dependencies import get_current_identity, get_db_session
from ..schemas.analytics import (
    QuizAttemptResponseSchema,
    RecordQuizAttemptRequestSchema,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.post(
    "/quiz-attempts",
    response_model=QuizAttemptResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
def record_quiz_attempt(
    request: RecordQuizAttemptRequestSchema,
    identity: Identity = Depends(get_current_identity),
    session: Session = Depends(get_db_session),
) -> QuizAttemptResponseSchema:
    """Record a completed quiz attempt for the calling identity.

    201 — creates exactly one new resource (a QuizAttempt), same
    convention `POST /assessments/quiz` uses.
    """
    use_case = build_record_quiz_attempt(session)

    result = use_case.execute(
        RecordQuizAttemptRequest(
            learner_id=str(identity.id),
            quiz_id=request.quiz_id,
            topic=request.topic,
            total_questions=request.total_questions,
            correct_count=request.correct_count,
        )
    )

    return QuizAttemptResponseSchema.from_attempt(result.attempt)
