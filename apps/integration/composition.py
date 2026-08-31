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
from infrastructure.integration import NasaApodClient, StubApodClient
from infrastructure.persistence import SqlAlchemyApodCacheRepository

from .use_cases import GetAstronomyPictureOfTheDay, RefreshAstronomyPictureOfTheDay


def build_apod_client() -> ApodClient:
    """Wire the real NasaApodClient adapter, configured from
    `INTEGRATION__*` settings — or the stub, if
    `INTEGRATION__SKIP_APOD_CALLS=true`.

    The stub check happens first and short-circuits, same
    "skipping means don't call any provider" reasoning
    `build_llm_client()` already documents for its own stub branch.
    Unlike that function, there's still no *provider* switch here after
    the stub check — only one real APOD source (NASA's own API) exists.
    """
    settings = get_settings().integration

    if settings.skip_apod_calls:
        return StubApodClient()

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
