"""Tests for RefreshAstronomyPictureOfTheDay."""

from __future__ import annotations

from datetime import UTC, datetime

from apps.integration.use_cases.refresh_astronomy_picture_of_the_day import (
    RefreshAstronomyPictureOfTheDay,
)
from domains.integration.src.ports import ApodEntry
from domains.integration.src.repositories import CachedApod
from domains.integration.tests.fakes.fake_apod_client import FakeApodClient
from domains.integration.tests.repositories.in_memory_apod_cache_repository import (
    InMemoryApodCacheRepository,
)


def _entry(title: str) -> ApodEntry:
    return ApodEntry(
        entry_date=datetime.now(UTC).date(),
        title=title,
        explanation="Some gas and dust, dramatically lit.",
        image_url="https://apod.nasa.gov/apod/image/nebula.jpg",
        media_type="image",
    )


class TestRefreshAstronomyPictureOfTheDay:
    def test_always_calls_client_even_with_an_existing_cache_entry(self) -> None:
        today = datetime.now(UTC).date()
        repository = InMemoryApodCacheRepository()
        repository.save(
            CachedApod(entry=_entry("Stale Entry"), cached_at=datetime.now(UTC))
        )
        client = FakeApodClient(entries=[_entry("Fresh Entry")])

        use_case = RefreshAstronomyPictureOfTheDay(repository=repository, client=client)
        result = use_case.execute()

        assert client.call_count == 1
        assert result.entry.title == "Fresh Entry"

        cached = repository.find_by_date(today)
        assert cached is not None
        assert cached.entry.title == "Fresh Entry"

    def test_overwrites_todays_cached_entry(self) -> None:
        today = datetime.now(UTC).date()
        repository = InMemoryApodCacheRepository()
        repository.save(
            CachedApod(entry=_entry("Original"), cached_at=datetime.now(UTC))
        )
        client = FakeApodClient(entries=[_entry("Replacement")])

        RefreshAstronomyPictureOfTheDay(repository=repository, client=client).execute()

        cached = repository.find_by_date(today)
        assert cached is not None
        assert cached.entry.title == "Replacement"

    def test_populates_cache_when_nothing_was_cached_yet(self) -> None:
        today = datetime.now(UTC).date()
        repository = InMemoryApodCacheRepository()
        client = FakeApodClient(entries=[_entry("Brand New")])

        RefreshAstronomyPictureOfTheDay(repository=repository, client=client).execute()

        cached = repository.find_by_date(today)
        assert cached is not None
        assert cached.entry.title == "Brand New"
