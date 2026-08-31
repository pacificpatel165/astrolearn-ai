"""Integration (Astronomy Picture of the Day) HTTP endpoints — Batch 19.

`GET /integration/apod` — open to any authenticated identity, not
Admin-only. Viewing today's APOD is a learner-facing action (the whole
point is the `/topics` card any signed-in student sees), same access
rule `GET /analytics/quiz-attempts/me/progress` already uses for a
learner-facing read.

`POST /integration/apod/refresh` — `require_admin`-gated, per the
AskUserQuestion-confirmed design (2026-08-30): forcing an early fetch
from NASA's live API is an operational action, not something an
ordinary learner needs, same reasoning every other manual-trigger
Admin action in this codebase (`POST /identities/{id}/activate`, etc.)
already follows.

`ApodProviderError` (raised when the call to NASA's API itself fails —
network error, non-2xx status, malformed JSON) is mapped in `errors.py`,
registered in `main.py`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from apps.integration.composition import (
    build_get_astronomy_picture_of_the_day,
    build_refresh_astronomy_picture_of_the_day,
)

from ..dependencies import get_current_identity, get_db_session, require_admin
from ..schemas.integration import ApodResponseSchema

router = APIRouter(prefix="/integration", tags=["integration"])


@router.get(
    "/apod",
    response_model=ApodResponseSchema,
    dependencies=[Depends(get_current_identity)],
)
def get_astronomy_picture_of_the_day(
    session: Session = Depends(get_db_session),
) -> ApodResponseSchema:
    """Return today's Astronomy Picture of the Day, serving the cached
    copy for today if one already exists and only calling out to NASA's
    API on a cache miss (see `GetAstronomyPictureOfTheDay`'s own
    docstring).

    `dependencies=[Depends(get_current_identity)]`, not a captured
    parameter — this endpoint doesn't need the caller's own identity
    value, only proof that they're signed in, same pattern
    `require_admin` already uses for gate-only dependencies.
    """
    use_case = build_get_astronomy_picture_of_the_day(session)

    result = use_case.execute()

    return ApodResponseSchema.from_entry(result.entry)


@router.post(
    "/apod/refresh",
    response_model=ApodResponseSchema,
    dependencies=[Depends(require_admin)],
)
def refresh_astronomy_picture_of_the_day(
    session: Session = Depends(get_db_session),
) -> ApodResponseSchema:
    """Force a fresh fetch of today's Astronomy Picture of the Day from
    NASA's API, overwriting whatever was already cached for today (see
    `RefreshAstronomyPictureOfTheDay`'s own docstring).

    Admin-only. Not a 201 — this doesn't create a new kind of resource,
    it overwrites the one row that already represents "today's APOD,"
    same reasoning a PUT-style overwrite would normally get a 200, not
    a 201, elsewhere in this codebase.
    """
    use_case = build_refresh_astronomy_picture_of_the_day(session)

    result = use_case.execute()

    return ApodResponseSchema.from_entry(result.entry)
