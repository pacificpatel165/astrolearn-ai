"""ListRoles Use Case — apps/identity's Application layer.

Batch-39d: the one piece Batch-39a's RoleRepository always had
(`find_all()`) but nothing used yet. The admin GUI for assign/revoke
needs a real catalog to offer, not require an Admin to already know
every role name that happens to exist — same reasoning
ListAllIdentities/ListPendingIdentities already established for their
own "list everything" queries.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.entities import Role
from domains.identity.src.repositories import RoleRepository


@dataclass(frozen=True, slots=True)
class ListRolesResult:
    """Output for the List Roles use case.

    No `events` field, same reasoning as every other list use case here
    — a query, nothing happened, nothing worth recording.
    """

    roles: list[Role]


class ListRoles:
    """Orchestrates Batch-39d — List Roles.

    No request object, no domain service, no `save()` — a plain
    pass-through to the repository, same minimal shape as
    ListAllIdentities.
    """

    def __init__(self, *, repository: RoleRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self) -> ListRolesResult:
        """Return every Role in the catalog."""

        roles = self._repository.find_all()

        return ListRolesResult(roles=roles)
