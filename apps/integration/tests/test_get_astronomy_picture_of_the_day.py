"""Tests for GetAstronomyPictureOfTheDay."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from apps.integration.use_cases.get_astronomy_picture_of_the_day import (
    GetAstronomyPictureOfTheDay,
)
from domains.integration.src.ports import ApodEntry
from domains.integration.src.repositories import CachedApod
from domains.integration.tests.fakes.fake_apod_client import FakeApodClient
from domains.integration.tests.repositories.in_memory_apod_cache_repository import (
    InMemoryApodCacheRepository,
)


def _entry(entry_date: date) -> ApodEntry:
    return ApodEntry(
        entry_date=entry_date,
        title="A Nice Nebula",
        explanation="Some gas and dust, dramatically lit.",
        image_url="https://apod.nasa.gov/apod/image/nebula.jpg",
        media_type="image",
    )


class TestGetAstronomyPictureOfTheDay:
    def test_cache_hit_returns_cached_entry_without_calling_client(self) -> None:
        today = datetime.now(UTC).date()
        repository = InMemoryApodCacheRepository()
        repository.save(CachedApod(entry=_entry(today), cached_at=datetime.now(UTC)))
        client = FakeApodClient()

        use_case = GetAstronomyPictureOfTheDay(repository=repository, client=client)
        result = use_case.execute()

        assert result.from_cache is True
        assert result.entry.entry_date == today
        assert client.call_count == 0

    def test_cache_miss_fetches_from_client_and_caches_result(self) -> None:
        today = datetime.now(UTC).date()
        repository = InMemoryApodCacheRepository()
        client = FakeApodClient(entries=[_entry(today)])

        use_case = GetAstronomyPictureOfTheDay(repository=repository, client=client)
        result = use_case.execute()

        assert result.from_cache is False
        assert result.entry.entry_date == today
        assert client.call_count == 1

        cached = repository.find_by_date(today)
        assert cached is not None
        assert cached.entry == result.entry

    def test_stale_cache_for_a_different_date_is_treated_as_a_miss(self) -> None:
        yesterday = datetime.now(UTC).date() - timedelta(days=1)
        today = datetime.now(UTC).date()
        repository = InMemoryApodCacheRepository()
        repository.save(
            CachedApod(entry=_entry(yesterday), cached_at=datetime.now(UTC))
        )
        client = FakeApodClient(entries=[_entry(today)])

        use_case = GetAstronomyPictureOfTheDay(repository=repository, client=client)
        result = use_case.execute()

        assert result.from_cache is False
        assert result.entry.entry_date == today
        assert client.call_count == 1
