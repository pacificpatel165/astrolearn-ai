"""Request/response schemas for Integration (Astronomy Picture of the
Day) endpoints — Batch 19.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from domains.integration.src.ports import ApodEntry


class ApodResponseSchema(BaseModel):
    """HTTP response body representing one day's Astronomy Picture of
    the Day, for both `GET /integration/apod` and
    `POST /integration/apod/refresh` — the two endpoints return the
    same shape, they just differ in whether the cache is consulted
    first (see each router function's own docstring).

    Field names mirror NASA's own APOD API response shape
    (`date`/`title`/`explanation`/`url`/`media_type`), not this
    project's internal `ApodEntry.entry_date`/`image_url` names — this
    is the HTTP boundary's own vocabulary, same reasoning every other
    `*ResponseSchema` in this codebase already follows for not just
    re-exporting a domain type's field names verbatim.
    """

    date: date
    title: str
    explanation: str
    url: str
    media_type: str

    @classmethod
    def from_entry(cls, entry: ApodEntry) -> ApodResponseSchema:
        """Build the response projection from a real ApodEntry."""
        return cls(
            date=entry.entry_date,
            title=entry.title,
            explanation=entry.explanation,
            url=entry.image_url,
            media_type=entry.media_type,
        )
