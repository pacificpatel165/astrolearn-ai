"""GetAstronomyPictureOfTheDay use case."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from domains.integration.src.ports import ApodClient, ApodEntry
from domains.integration.src.repositories import ApodCacheRepository, CachedApod


@dataclass(frozen=True, slots=True)
class GetAstronomyPictureOfTheDayResult:
    """The APOD entry for today, plus whether it came from cache."""

    entry: ApodEntry
    from_cache: bool


class GetAstronomyPictureOfTheDay:
    """Return today's Astronomy Picture of the Day, serving the cached
    copy when one already exists for today and only calling out to
    NASA's API on a cache miss.

    No Request dataclass — like `ListAllIdentities`, this use case has
    nothing for a caller to parameterize; "today" is computed
    internally rather than passed in, so callers always get the
    current day's picture.
    """

    def __init__(self, *, repository: ApodCacheRepository, client: ApodClient) -> None:
        """Initialize with the cache repository and the APOD client."""
        self._repository = repository
        self._client = client

    def execute(self) -> GetAstronomyPictureOfTheDayResult:
        """Return today's cached entry if present, otherwise fetch it
        from NASA's API, cache it, and return it.
        """
        # ruff's DTZ011 flags bare `date.today()` — it silently uses the
        # host machine's local timezone, which can disagree with UTC
        # around a day boundary. `datetime.now(UTC).date()` is explicit
        # about which timezone "today" means, same reasoning this
        # project already applies to every `datetime.now(UTC)` call
        # elsewhere (e.g. `cached_at` just below).
        today = datetime.now(UTC).date()
        cached = self._repository.find_by_date(today)
        if cached is not None:
            return GetAstronomyPictureOfTheDayResult(
                entry=cached.entry, from_cache=True
            )

        entry = self._client.fetch_today()
        self._repository.save(CachedApod(entry=entry, cached_at=datetime.now(UTC)))
        return GetAstronomyPictureOfTheDayResult(entry=entry, from_cache=False)
