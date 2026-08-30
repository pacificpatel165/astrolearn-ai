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

Batch C adds `GET /analytics/quiz-attempts/me/progress` — a learner's
own attempted/passed/failed rollup, grouped by topic. Same access rule:
open to any authenticated identity, always scoped to the caller's own
`learner_id`, never a path/query parameter naming someone else.

Batch D adds `GET /analytics/students-progress` — every student's
attempted/passed/failed rollup, grouped by (student, topic), with a
display email attached. `require_admin`-gated, same dependency every
other Admin-only endpoint in this codebase uses (`GET /identities`,
`POST /identities/{id}/activate`, etc.) — a 403, not a 401, for an
authenticated non-Admin caller, same reasoning `require_admin`'s own
docstring gives.

Session 3, Batch 13 adds `GET /analytics/quiz-attempts` — the raw,
ungrouped attempt list (`ListAllQuizAttempts`, wired ahead of time
since Batch B but never reachable over HTTP until now), each row with
a display email attached the same way `students-progress` already
does. Also `require_admin`-gated: an individual attempt row (quiz_id,
exact timestamp, exact score) is more granular than the rollup, so the
access rule can only be at least as strict, never looser.

Session 3, Batch 14 adds pagination/sorting/filtering query params to
both Admin-facing reads, confirmed via AskUserQuestion (2026-08-26):
`page`/`page_size` (`page + page_size` style, not `offset + limit` —
more natural for a GUI table with page-number controls), `topic`/
`student_email` filters on both, `passed` additionally on the raw
attempt list. `sort_by` is a `Literal` per endpoint (FastAPI/Pydantic
reject an unlisted value with a 422 automatically, no manual
validation needed) — see each use case's own `Request` dataclass for
the allowed fields and each endpoint's default. `students-progress`
pages by *student*, not by row — a student's topics never split
across two pages — while `quiz-attempts` pages by row, since each row
already is its own paging unit; see `GetAllStudentsProgress`'s own
docstring for why the two differ.

Session 3, Batch 15 adds `GET /analytics/topic-pass-rates` — the data
behind the Admin Analytics page's chart, confirmed via AskUserQuestion
(2026-08-26) as "pass rate per topic, across all students" over
per-student attempt counts or a single overall pass/fail split.
`require_admin`-gated for consistency with the rest of this page, even
though the payload itself (topic-level aggregates only, no learner
identity) isn't personal data the way the other two reads are.
Unpaginated — see `GetTopicPassRates`'s own docstring for why.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from apps.analytics.composition import (
    build_get_all_students_progress,
    build_get_my_progress_by_topic,
    build_get_topic_pass_rates,
    build_list_all_quiz_attempts,
    build_record_quiz_attempt,
)
from apps.analytics.use_cases import (
    GetAllStudentsProgressRequest,
    GetMyProgressByTopicRequest,
    ListAllQuizAttemptsRequest,
    RecordQuizAttemptRequest,
)
from domains.identity.src.aggregates import Identity

from ..dependencies import get_current_identity, get_db_session, require_admin
from ..schemas.analytics import (
    AllQuizAttemptsResponseSchema,
    AllStudentsProgressResponseSchema,
    MyProgressResponseSchema,
    QuizAttemptResponseSchema,
    RecordQuizAttemptRequestSchema,
    TopicPassRatesResponseSchema,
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


@router.get(
    "/quiz-attempts/me/progress",
    response_model=MyProgressResponseSchema,
)
def get_my_progress(
    topic: str | None = Query(default=None),
    identity: Identity = Depends(get_current_identity),
    session: Session = Depends(get_db_session),
) -> MyProgressResponseSchema:
    """Return the calling identity's own attempted/passed/failed rollup,
    grouped by topic.

    Computed live off the repository on every call (see
    `GetMyProgressByTopic`'s own docstring) — the GUI's Progress tab can
    safely re-request the same topic and always get the current state,
    no caching to invalidate.

    `topic`, if given, scopes the result to just that topic (still a
    `topics` list, with zero or one entries) — optional query param, not
    a path segment, since "no topic" (every topic the learner has
    attempted) is a fully valid, and the default, request shape.
    """
    use_case = build_get_my_progress_by_topic(session)

    result = use_case.execute(
        GetMyProgressByTopicRequest(learner_id=str(identity.id), topic=topic)
    )

    return MyProgressResponseSchema.from_result(result)


@router.get(
    "/students-progress",
    response_model=AllStudentsProgressResponseSchema,
    dependencies=[Depends(require_admin)],
)
def get_all_students_progress(
    topic: str | None = Query(default=None),
    student_email: str | None = Query(default=None),
    sort_by: Literal[
        "student_email", "total_attempted", "total_passed", "total_failed"
    ] = Query(default="student_email"),
    sort_dir: Literal["asc", "desc"] = Query(default="asc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_db_session),
) -> AllStudentsProgressResponseSchema:
    """Return every student's attempted/passed/failed rollup, grouped by
    (student, topic), accumulated across every attempt ever recorded,
    filtered/sorted/paged **by student** — a page never splits one
    student's topics across two pages.

    Admin-only. Computed live, same no-caching reasoning `get_my_progress`
    already gives — an Admin re-opening this page always sees whatever's
    been recorded since the last load.
    """
    use_case = build_get_all_students_progress(session)

    result = use_case.execute(
        GetAllStudentsProgressRequest(
            topic=topic,
            student_email=student_email,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            page_size=page_size,
        )
    )

    return AllStudentsProgressResponseSchema.from_result(result)


@router.get(
    "/quiz-attempts",
    response_model=AllQuizAttemptsResponseSchema,
    dependencies=[Depends(require_admin)],
)
def list_all_quiz_attempts(
    topic: str | None = Query(default=None),
    student_email: str | None = Query(default=None),
    passed: bool | None = Query(default=None),
    sort_by: Literal[
        "completed_at", "student_email", "topic", "score_percentage"
    ] = Query(default="completed_at"),
    sort_dir: Literal["asc", "desc"] = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_db_session),
) -> AllQuizAttemptsResponseSchema:
    """Return every recorded QuizAttempt across every learner, filtered/
    sorted/paged by row (the raw list `students-progress` groups away),
    most recently completed first by default.

    Admin-only, same reasoning as `get_all_students_progress`. Computed
    live off the repository, same no-caching convention every other
    Analytics read in this router already follows.
    """
    use_case = build_list_all_quiz_attempts(session)

    result = use_case.execute(
        ListAllQuizAttemptsRequest(
            topic=topic,
            student_email=student_email,
            passed=passed,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            page_size=page_size,
        )
    )

    return AllQuizAttemptsResponseSchema.from_result(result)


@router.get(
    "/topic-pass-rates",
    response_model=TopicPassRatesResponseSchema,
    dependencies=[Depends(require_admin)],
)
def get_topic_pass_rates(
    session: Session = Depends(get_db_session),
) -> TopicPassRatesResponseSchema:
    """Return every topic's pass rate, accumulated across every
    student's recorded attempts — the data behind the Admin Analytics
    page's chart.

    Admin-only, unpaginated. Computed live, same no-caching convention
    every other Analytics read in this router already follows.
    """
    use_case = build_get_topic_pass_rates(session)

    result = use_case.execute()

    return TopicPassRatesResponseSchema.from_result(result)
