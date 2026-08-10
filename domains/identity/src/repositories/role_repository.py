"""Role Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.identity.src.entities.role import Role
from domains.identity.src.value_objects.role_id import RoleId
from domains.identity.src.value_objects.role_name import RoleName


@runtime_checkable
class RoleRepository(Protocol):
    """Port for persisting and retrieving Role entities.

    Batch-39a: the piece `RegisterIdentity`'s own comment has flagged
    since Batch-07/09 — "Role management doesn't exist as its own
    capability yet (no RoleRepository)... revisit once Role/Permission
    management is built out as a real use case (e.g. so two Students
    share one 'Student' Role row rather than each getting their own)."
    Today every self-registration constructs a brand-new `Role.create()`
    inline; this port is what lets that become "look up the shared
    Student role" instead (Batch-39c retrofits `RegisterIdentity` to do
    exactly that — not part of this batch).

    Same shape and reasoning as `IdentityRepository`: a dependency-
    inverted interface the domain declares and infrastructure satisfies
    structurally (Protocol matching), never the reverse (ADR-001).

    `find_by_name` exists because "is there already a Role called
    'Student'" is the one lookup every real use case here needs —
    RegisterIdentity's retrofit, and an Admin's AssignRole/RevokeRole
    (Batch-39b) picking a role by the name an Admin actually recognizes,
    not by an opaque id they'd have to look up separately. `find_all`
    exists for the same reason `IdentityRepository.find_all()` does: the
    admin dashboard (Batch-39d) needs a full catalog to choose from, not
    a set of individually-known ids.

    Permissions are deliberately out of scope here — `Role.permissions`
    stays in-memory-only for now (every `Role` this port persists is
    saved with an empty permission set, since nothing in this codebase
    assigns one yet); persisting permissions is real future work once a
    use case actually needs to check one, not modeled speculatively
    ahead of that.
    """

    def save(self, role: Role) -> None:
        """Persist a new or modified Role."""
        ...

    def find_by_id(self, role_id: RoleId) -> Role | None:
        """Return the Role with the given id, or None if not found."""
        ...

    def find_by_name(self, name: RoleName) -> Role | None:
        """Return the Role with the given name, or None if not found.

        Role names are the catalog's real-world identity — an Admin
        thinks in terms of "the Teacher role," never its id — so this is
        the lookup RegisterIdentity's retrofit (Batch-39c) and
        AssignRole/RevokeRole (Batch-39b) actually need day to day.
        """
        ...

    def find_all(self) -> list[Role]:
        """Return every Role in the catalog.

        Batch-39d's admin dashboard needs this to offer a real list of
        assignable roles, rather than requiring an Admin to already know
        a role's exact name or id.
        """
        ...
