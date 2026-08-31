"""Astronomy Picture of the Day (APOD) Client Port."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol, runtime_checkable


@dataclass(frozen=True, slots=True)
class ApodEntry:
    """One day's NASA Astronomy Picture of the Day.

    A plain data-carrier, not a domain aggregate — this batch has no
    business invariant to enforce beyond "did the call to NASA
    succeed," which `ApodProviderError` already covers. Fields mirror
    NASA's own response one-to-one, trimmed to what this app actually
    displays (no `hdurl`, `copyright`, `service_version`).

    `media_type` is kept (not assumed to always be "image") because
    NASA's APOD occasionally publishes a video for the day instead — a
    caller (the GUI) needs to know which one it got before deciding
    whether to render an `<img>` or a link/embed.
    """

    entry_date: date
    title: str
    explanation: str
    image_url: str
    media_type: str


@runtime_checkable
class ApodClient(Protocol):
    """Port for fetching NASA's Astronomy Picture of the Day.

    Named `ports/`, not `repositories/` — same reasoning `LLMClient`'s
    own docstring gives: this is an outbound call to an external
    service, not a persistence port for state this app owns. Caching
    the result (Batch 18's `ApodCacheRepository`) is a separate,
    persistence-layer concern from fetching it.

    One method, deliberately minimal for this first slice — always
    "today's" entry, no historical date lookups (NASA's API supports a
    `date` query param, but nothing in this app asks for one yet).
    `NasaApodClient` (infrastructure/integration/) is the real adapter;
    `FakeApodClient` (domains/integration/tests/fakes/) is the test
    fake.
    """

    def fetch_today(self) -> ApodEntry:
        """Return today's Astronomy Picture of the Day.

        Raises:
            ApodProviderError: If the call fails for any reason (auth,
                timeout, rate limit, malformed response, network error).
        """
        ...
