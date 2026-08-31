"""SQLAlchemy-backed ApodCacheRepository adapter."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.integration.src.repositories import CachedApod
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .apod_cache_mapper import apply_to_model, to_domain, to_model
from .models.apod_cache_model import ApodCacheModel


class SqlAlchemyApodCacheRepository:
    """Postgres-backed implementation of the Integration domain's
    ApodCacheRepository port, via SQLAlchemy.

    `find_by_date` relies on `apod_cache.entry_date`'s unique index
    (see that model's own docstring) to stay cheap as the table grows —
    though in practice this table never grows past one row per real
    calendar day. `save` looks up by `entry_date` first to decide
    insert vs. update, same pattern `SqlAlchemyIdentityRepository.save`
    uses for its own primary-key lookup — the difference here is the
    lookup key is a business date, not a synthetic id, since that's
    this repository's only real lookup key (see `CachedApod`'s own
    docstring for why no synthetic id exists at the domain layer).
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def find_by_date(self, entry_date: date) -> CachedApod | None:
        """Return the cached APOD for `entry_date`, or None."""
        try:
            statement = select(ApodCacheModel).where(
                ApodCacheModel.entry_date == entry_date
            )
            model = self._session.execute(statement).scalar_one_or_none()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None

    def save(self, cached: CachedApod) -> None:
        """Persist `cached`, overwriting any existing entry for the
        same date.
        """
        try:
            statement = select(ApodCacheModel).where(
                ApodCacheModel.entry_date == cached.entry.entry_date
            )
            model = self._session.execute(statement).scalar_one_or_none()

            if model is None:
                self._session.add(to_model(cached))
            else:
                apply_to_model(cached, model)

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)
