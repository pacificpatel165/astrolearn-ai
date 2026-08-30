"""SQLAlchemy ORM model for Identity — storage shape only.

This is a deliberately separate class from
`domains.identity.src.aggregates.Identity`. The aggregate expresses business
behavior — invariants, state transitions, domain events — and must never
import SQLAlchemy (ADR-001, mechanically enforced by
tests/architecture/test_domain_boundaries.py). This class expresses storage
shape only: column types, table name, indexes. It knows nothing about
business rules, and nothing in `domains/` ever imports it. Mapping between
the two shapes happens explicitly, in `infrastructure/persistence/identity_mapper.py`
— never automatically, and never in both directions by accident.

**Known simplification, tracked not hidden:** roles are stored as an
embedded JSON snapshot (`id`, `name`, `description` per role), not as
normalized `roles`/`permissions` tables with foreign keys. This matches the
simplification already documented for `RegisterIdentity` in
`MASTER_PROGRESS.md`: there is no `RoleRepository` or Role-management
capability yet, so a fully relational Role/Permission schema would be
modeling a capability that doesn't exist as a real use case. Revisit once
Role/Permission management becomes its own vertical.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import JSON, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class IdentityModel(Base):
    """ORM row shape for the `identities` table."""

    __tablename__ = "identities"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    actor_type: Mapped[str] = mapped_column(String(20))
    # Session 3, Batch 16. Not nullable: every row from this point on has
    # a real display name — either supplied at registration or backfilled
    # for pre-existing rows by migration 0013 (from the email's local
    # part). `DisplayName.MAX_LENGTH` is 100, matching the value object.
    display_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(30))
    roles: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    lock_reason: Mapped[str | None] = mapped_column(String(60), nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    locked_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    version: Mapped[int] = mapped_column(Integer)

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"IdentityModel(id={self.id!r}, email={self.email!r}, "
            f"status={self.status!r})"
        )
