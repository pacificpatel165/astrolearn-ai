"""SQLAlchemy ORM model for Role — storage shape only.

Same separation `identity_model.py` already established: this is a
deliberately separate class from `domains.identity.src.entities.Role`,
expressing storage shape only, never business behavior. Nothing in
`domains/` ever imports this.

Batch-39a: this is the "real" table `identity_model.py`'s own docstring
has been pointing to since Batch-07/09 — "revisit once Role/Permission
management becomes its own vertical." `name` is unique: the whole point
of this table existing is one shared row per role name ("Student"),
looked up rather than recreated on every registration (see
`RoleRepository`'s own docstring).

**Known simplification, tracked not hidden:** no `permissions` column —
`Role.permissions` stays in-memory-only for now, since nothing in this
codebase assigns one yet (see `RoleRepository`'s docstring). `identities
.roles` also stays exactly as it is (an embedded JSON snapshot per
identity, not a foreign key into this table) — Batch-39a only gives the
Role catalog itself a real home; making `IdentityModel.roles` reference
these rows relationally is a separate, bigger schema change with no
use case asking for it yet.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class RoleModel(Base):
    """ORM row shape for the `roles` table."""

    __tablename__ = "roles"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    description: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"RoleModel(id={self.id!r}, name={self.name!r})"
