"""Mapping between the Identity aggregate and its ORM row shape.

This module is the *only* place in the codebase that knows both shapes at
once — `domains.identity.src.aggregates.Identity` (business behavior) and
`infrastructure.persistence.models.IdentityModel` (storage columns).
Keeping the translation in one dedicated file, instead of inlining it into
the repository, means `SqlAlchemyIdentityRepository` only ever orchestrates
(query, translate exceptions, commit) and never contains mapping logic
itself — each file has exactly one reason to change.

Value objects are reconstructed with their plain dataclass constructor
(e.g. `Email(value=...)`), not their `from_string`/validating constructors.
That's deliberate: data coming out of Postgres was already validated the
moment it was written, so re-validating on every read would be redundant
work with no learning payoff. Contrast this with `_roles_from_json`, which
does use the validating `from_string` constructors — defensible either way,
kept here so both styles are visible side by side.
"""

from __future__ import annotations

from typing import Any

from domains.identity.src.aggregates.identity import Identity
from domains.identity.src.entities.role import Role
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    DisplayName,
    Email,
    IdentityId,
    IdentityStatus,
    LockMetadata,
    LockReason,
    PasswordHash,
    RoleId,
    RoleName,
)

from .models.identity_model import IdentityModel


def to_model(identity: Identity) -> IdentityModel:
    """Build a brand-new ORM row from an Identity aggregate (for inserts)."""

    lock_metadata = identity.lock_metadata

    return IdentityModel(
        id=identity.id.value,
        email=identity.email.value,
        actor_type=identity.actor_type.value,
        password_hash=identity.password_hash.value,
        status=identity.status.value,
        display_name=identity.display_name.value,
        roles=_roles_to_json(identity.roles),
        lock_reason=lock_metadata.reason.value if lock_metadata else None,
        locked_at=lock_metadata.locked_at if lock_metadata else None,
        locked_by=lock_metadata.locked_by if lock_metadata else None,
        created_at=identity.created_at,
        updated_at=identity.updated_at,
        last_login_at=identity.last_login_at,
        version=identity.version,
    )


def apply_to_model(identity: Identity, model: IdentityModel) -> None:
    """Overwrite an existing ORM row's columns from an Identity aggregate.

    Used for updates rather than `to_model`, so SQLAlchemy's unit of work
    sees an in-place mutation of an already-tracked row instead of a second,
    unrelated object with the same primary key.
    """

    lock_metadata = identity.lock_metadata

    model.email = identity.email.value
    model.actor_type = identity.actor_type.value
    model.password_hash = identity.password_hash.value
    model.status = identity.status.value
    model.display_name = identity.display_name.value
    model.roles = _roles_to_json(identity.roles)
    model.lock_reason = lock_metadata.reason.value if lock_metadata else None
    model.locked_at = lock_metadata.locked_at if lock_metadata else None
    model.locked_by = lock_metadata.locked_by if lock_metadata else None
    model.updated_at = identity.updated_at
    model.last_login_at = identity.last_login_at
    model.version = identity.version


def to_domain(model: IdentityModel) -> Identity:
    """Reconstruct an Identity aggregate from an ORM row.

    Calls `Identity`'s plain constructor, not `Identity.create()` —
    `create()` is for *new* identities and records an `IdentityRegistered`
    event; reconstructing a row that already exists in Postgres must not
    re-fire that event. This is exactly the distinction the aggregate's own
    docstring on `__init__` already calls out.
    """

    lock_metadata: LockMetadata | None = None

    if model.status == IdentityStatus.LOCKED.value:
        assert model.lock_reason is not None
        assert model.locked_at is not None
        assert model.locked_by is not None

        lock_metadata = LockMetadata(
            reason=LockReason(model.lock_reason),
            locked_at=model.locked_at,
            locked_by=model.locked_by,
        )

    return Identity(
        id=IdentityId(model.id),
        email=Email(model.email),
        actor_type=ActorType(model.actor_type),
        password_hash=PasswordHash(model.password_hash),
        status=IdentityStatus(model.status),
        display_name=DisplayName(model.display_name),
        roles=_roles_from_json(model.roles),
        lock_metadata=lock_metadata,
        created_at=model.created_at,
        updated_at=model.updated_at,
        last_login_at=model.last_login_at,
        version=model.version,
    )


def _roles_to_json(roles: frozenset[Role]) -> list[dict[str, Any]]:
    """Flatten a Role set into the JSON snapshot this model stores."""
    return [
        {
            "id": str(role.id),
            "name": role.name.value,
            "description": role.description.value,
        }
        for role in roles
    ]


def _roles_from_json(raw_roles: list[dict[str, Any]]) -> set[Role]:
    """Rebuild Role entities from the JSON snapshot."""
    return {
        Role(
            id=RoleId.from_string(raw["id"]),
            name=RoleName.from_string(raw["name"]),
            description=Description.from_string(raw["description"]),
        )
        for raw in raw_roles
    }
