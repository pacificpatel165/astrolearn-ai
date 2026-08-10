"""Mapping between the Role entity and its ORM row shape.

Same one-file-knows-both-shapes convention `identity_mapper.py`
established: `SqlAlchemyRoleRepository` only orchestrates (query,
translate exceptions, commit), never maps.

`created_at` is infrastructure-only bookkeeping, not a business-tracked
timestamp — `domains.identity.src.entities.Role` has no `created_at` of
its own (it wasn't needed for anything the aggregate or a use case does),
so this module supplies it purely as row metadata: set once at insert
time in `to_model`, deliberately left untouched in `apply_to_model` so
renaming a Role later doesn't silently reset when it was first created.
"""

from __future__ import annotations

from datetime import UTC, datetime

from domains.identity.src.entities.role import Role
from domains.identity.src.value_objects import Description, RoleId, RoleName

from .models.role_model import RoleModel


def to_model(role: Role) -> RoleModel:
    """Build a brand-new ORM row from a Role entity (for inserts)."""
    return RoleModel(
        id=role.id.value,
        name=role.name.value,
        description=role.description.value,
        created_at=datetime.now(UTC),
    )


def apply_to_model(role: Role, model: RoleModel) -> None:
    """Overwrite an existing ORM row's columns from a Role entity.

    `created_at` is intentionally not touched here — see this module's
    own docstring.
    """
    model.name = role.name.value
    model.description = role.description.value


def to_domain(model: RoleModel) -> Role:
    """Reconstruct a Role entity from an ORM row.

    Permissions round-trip as an always-empty set — see
    `RoleRepository`'s own docstring for why this table doesn't persist
    them yet.
    """
    return Role(
        id=RoleId(model.id),
        name=RoleName.from_string(model.name),
        description=Description.from_string(model.description),
    )
