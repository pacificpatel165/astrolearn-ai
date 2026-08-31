"""Mapping between CachedApod and its ORM row shape. Same
one-file-knows-both-shapes convention `cached_quiz_question_mapper.py`
established.
"""

from __future__ import annotations

from uuid import uuid4

from domains.integration.src.ports import ApodEntry
from domains.integration.src.repositories import CachedApod

from .models.apod_cache_model import ApodCacheModel


def to_model(cached: CachedApod) -> ApodCacheModel:
    """Build a brand-new ORM row from a CachedApod (for inserts).

    Generates a fresh `id` here, not on `CachedApod` itself — unlike
    `CachedQuizQuestion`, `CachedApod` carries no id of its own (see its
    own docstring for why); the synthetic primary key is a pure
    persistence-layer detail this mapper is responsible for.
    """
    return ApodCacheModel(
        id=uuid4(),
        entry_date=cached.entry.entry_date,
        title=cached.entry.title,
        explanation=cached.entry.explanation,
        image_url=cached.entry.image_url,
        media_type=cached.entry.media_type,
        cached_at=cached.cached_at,
    )


def apply_to_model(cached: CachedApod, model: ApodCacheModel) -> None:
    """Overwrite an existing ORM row's columns from a CachedApod.

    Used for the upsert path (`RefreshAstronomyPictureOfTheDay`
    overwriting an already-cached day) — same in-place-mutation
    reasoning `identity_mapper.py`'s `apply_to_model` gives, so
    SQLAlchemy's unit of work sees an update, not a second row with a
    duplicate `entry_date`.
    """
    model.title = cached.entry.title
    model.explanation = cached.entry.explanation
    model.image_url = cached.entry.image_url
    model.media_type = cached.entry.media_type
    model.cached_at = cached.cached_at


def to_domain(model: ApodCacheModel) -> CachedApod:
    """Reconstruct a CachedApod from an ORM row."""
    return CachedApod(
        entry=ApodEntry(
            entry_date=model.entry_date,
            title=model.title,
            explanation=model.explanation,
            image_url=model.image_url,
            media_type=model.media_type,
        ),
        cached_at=model.cached_at,
    )
