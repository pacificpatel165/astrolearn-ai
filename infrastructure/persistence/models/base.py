"""Shared SQLAlchemy declarative base for all ORM models.

One `Base` per application, not one per domain — this is the standard
SQLAlchemy convention. Every ORM model this project ever adds, across every
future domain's persistence adapter (Knowledge, Learning, Assessment, ...),
maps onto this single `Base`, so schema-wide operations (`Base.metadata.create_all`,
and eventually an Alembic autogenerate) see the whole schema at once instead
of one fragment per domain.
"""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base every infrastructure ORM model inherits from."""
