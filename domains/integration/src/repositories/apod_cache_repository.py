"""ApodCache Repository Port — Integration Domain Batch 18."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol, runtime_checkable

from domains.integration.src.ports import ApodEntry


@dataclass(frozen=True, slots=True)
class CachedApod:
    """One `ApodEntry` plus when it was stored — the unit this
    repository persists and returns.

    Deliberately not a full domain aggregate the way
    `CachedQuizQuestion` is (its own id, its own value object,
    `.create()`/`__init__` split). That heavier shape earns its keep
    for CachedQuizQuestion because it has real repository lookups by a
    *different* key (`source_fact_id`) than storage identity implies.
    Here, the natural key and the only ever lookup key are the same
    thing — `entry.entry_date` — so a synthetic id would exist only to
    satisfy a convention, not to do anything. Kept as a plain
    dataclass, same minimalism `ApodEntry` itself already established
    for this domain.
    """

    entry: ApodEntry
    cached_at: datetime


@runtime_checkable
class ApodCacheRepository(Protocol):
    """Port for persisting and looking up cached APOD entries, one per
    calendar date.

    Two operations: `find_by_date` (what `GetAstronomyPictureOfTheDay`
    checks before calling NASA) and `save` (upsert — overwrites
    whatever was cached for that date, since `RefreshAstronomyPicture
    OfTheDay` must be able to replace an already-cached entry, unlike
    `CachedQuizQuestionRepository.save`'s insert-only contract).
    """

    def find_by_date(self, entry_date: date) -> CachedApod | None:
        """Return the cached APOD for `entry_date`, or None if nothing
        has been cached for it yet.
        """
        ...

    def save(self, cached: CachedApod) -> None:
        """Persist `cached`, overwriting any existing entry for the
        same `cached.entry.entry_date`.
        """
        ...
