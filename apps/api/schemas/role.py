"""Request/response schemas for Role endpoints — Batch-39d."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from domains.identity.src.entities import Role


class RoleResponseSchema(BaseModel):
    """HTTP response body representing one entry in the Role catalog.

    A thin projection (id, name, description) — same "not the full
    entity" reasoning IdentityResponseSchema's own docstring already
    gives. No `permissions` field: `Role.permissions` isn't persisted
    yet (see RoleRepository's own docstring), so there's nothing real to
    project here today.
    """

    id: str
    name: str
    description: str

    @classmethod
    def from_role(cls, role: "Role") -> "RoleResponseSchema":
        """Build the response projection from a real Role entity."""
        return cls(
            id=str(role.id),
            name=role.name.value,
            description=role.description.value,
        )
