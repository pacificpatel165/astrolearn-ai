"""Composition Root for apps/integration — wires real adapters together.

Same role `apps/ai_intelligence/composition.py`/`apps/identity/composition.py`
play for their domains: the one file allowed to import concrete
infrastructure classes (`infrastructure.integration`,
`infrastructure.persistence`) on behalf of this domain's application
layer. `GetAstronomyPictureOfTheDay`/`RefreshAstronomyPictureOfTheDay`
themselves only ever depend on `ApodClient`/`ApodCacheRepository`,
never on `infrastructure/` directly.

`build_apod_client()` takes no `Session`, same reasoning as
`build_llm_client()` — an outbound HTTP call to NASA's API has no
database unit-of-work to participate in, so it reads `get_settings()`
directly. `SqlAlchemyApodCacheRepository`, on the other hand, does
take the per-request `Session`, same as every other SQL repository
wired in this codebase.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from domains.integration.src.ports import ApodClient
from domains.integration.src.repositories import ApodCacheRepository
from infrastructure.config import get_settings
from infrastructure.integration import NasaApodClient
from infrastructure.persistence import SqlAlchemyApodCacheRepository

from .use_cases import GetAstronomyPictureOfTheDay, RefreshAstronomyPictureOfTheDay


def build_apod_client() -> ApodClient:
    """Wire the real NasaApodClient adapter, configured from
    `INTEGRATION__*` settings.

    No provider switch — unlike `build_llm_client()`, there's only one
    APOD source (NASA's own API), so no branch is needed here.
    """
    settings = get_settings().integration

    return NasaApodClient(
        api_key=settings.nasa_api_key,
        timeout_seconds=settings.request_timeout_seconds,
    )


def build_apod_cache_repository(session: Session) -> ApodCacheRepository:
    """Wire the real SqlAlchemyApodCacheRepository for one unit of work."""
    return SqlAlchemyApodCacheRepository(session)


def build_get_astronomy_picture_of_the_day(
    session: Session,
) -> GetAstronomyPictureOfTheDay:
    """Wire a fully real GetAstronomyPictureOfTheDay use case for one
    unit of work.
    """
    return GetAstronomyPictureOfTheDay(
        repository=build_apod_cache_repository(session),
        client=build_apod_client(),
    )


def build_refresh_astronomy_picture_of_the_day(
    session: Session,
) -> RefreshAstronomyPictureOfTheDay:
    """Wire a fully real RefreshAstronomyPictureOfTheDay use case for
    one unit of work.
    """
    return RefreshAstronomyPictureOfTheDay(
        repository=build_apod_cache_repository(session),
        client=build_apod_client(),
    )
