"""In-memory fake implementing ApodCacheRepository, for tests only."""

from __future__ import annotations

from datetime import date

from domains.integration.src.repositories import CachedApod


class InMemoryApodCacheRepository:
    """Dictionary-backed stand-in for the ApodCacheRepository port,
    keyed by `entry.entry_date` — mirrors the real adapter's
    one-row-per-date shape, including overwrite-on-save.
    """

    def __init__(self) -> None:
        self._cached: dict[date, CachedApod] = {}

    def find_by_date(self, entry_date: date) -> CachedApod | None:
        """Return the cached APOD for `entry_date`, or None."""
        return self._cached.get(entry_date)

    def save(self, cached: CachedApod) -> None:
        """Persist `cached`, overwriting any existing entry for the
        same date.
        """
        self._cached[cached.entry.entry_date] = cached
