"""RefreshAstronomyPictureOfTheDay use case."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from domains.integration.src.ports import ApodClient, ApodEntry
from domains.integration.src.repositories import ApodCacheRepository, CachedApod


@dataclass(frozen=True, slots=True)
class RefreshAstronomyPictureOfTheDayResult:
    """The freshly-fetched APOD entry, now cached for today."""

    entry: ApodEntry


class RefreshAstronomyPictureOfTheDay:
    """Force a fresh fetch of today's Astronomy Picture of the Day from
    NASA's API, overwriting any existing cache entry for today.

    Unlike `GetAstronomyPictureOfTheDay`, this use case never checks
    the cache before fetching — it exists specifically for the
    Admin-only manual "refresh" action, where the whole point is to
    bypass whatever is already cached. It still writes the result back
    through `ApodCacheRepository.save()`, which overwrites-by-date
    (see that port's own docstring), so a later `GetAstronomyPictureOfTheDay`
    call sees the refreshed entry.

    No Request dataclass, for the same reason as `GetAstronomyPictureOfTheDay`
    and `ListAllIdentities` — nothing for a caller to parameterize.
    """

    def __init__(self, *, repository: ApodCacheRepository, client: ApodClient) -> None:
        """Initialize with the cache repository and the APOD client."""
        self._repository = repository
        self._client = client

    def execute(self) -> RefreshAstronomyPictureOfTheDayResult:
        """Fetch today's entry from NASA's API and overwrite the cache."""
        entry = self._client.fetch_today()
        self._repository.save(CachedApod(entry=entry, cached_at=datetime.now(UTC)))
        return RefreshAstronomyPictureOfTheDayResult(entry=entry)
