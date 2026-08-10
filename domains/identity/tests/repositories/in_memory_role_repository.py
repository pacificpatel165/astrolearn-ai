"""In-memory fake implementing RoleRepository, for tests only.

Not a production adapter — mirrors InMemoryIdentityRepository's own
docstring: proves the RoleRepository port's contract is coherent and
usable, and lets application-layer tests run without a real database.
"""

from __future__ import annotations

from domains.identity.src.entities.role import Role
from domains.identity.src.value_objects.role_id import RoleId
from domains.identity.src.value_objects.role_name import RoleName


class InMemoryRoleRepository:
    """Dictionary-backed stand-in for the RoleRepository port."""

    def __init__(self) -> None:
        self._roles: dict[RoleId, Role] = {}

    def save(self, role: Role) -> None:
        """Persist a new or modified Role."""
        self._roles[role.id] = role

    def find_by_id(self, role_id: RoleId) -> Role | None:
        """Return the Role with the given id, or None if not found."""
        return self._roles.get(role_id)

    def find_by_name(self, name: RoleName) -> Role | None:
        """Return the Role with the given name, or None if not found."""
        for role in self._roles.values():
            if role.name == name:
                return role

        return None

    def find_all(self) -> list[Role]:
        """Return every Role in the catalog."""
        return list(self._roles.values())
