"""RevokeRole Use Case — UC-007, apps/identity's Application layer.

Batch-39b: the use case Batch-39a's RoleRepository was built to unblock
— USE_CASES.md has had UC-007 marked "Pending — same blocker as UC-006"
since that doc existed. Symmetric to AssignRole in almost every way; see
that use case's own docstring for the shared reasoning (two lookups,
name over id, existence-checking split between this layer and the
repositories).
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.events import DomainEvent
from domains.identity.src.exceptions import IdentityNotFoundError, RoleNotFoundError
from domains.identity.src.repositories import IdentityRepository, RoleRepository
from domains.identity.src.value_objects import IdentityId, RoleName


@dataclass(frozen=True, slots=True)
class RevokeRoleRequest:
    """Input for the Revoke Role use case."""

    identity_id: str
    role_name: str


@dataclass(frozen=True, slots=True)
class RevokeRoleResult:
    """Output for the Revoke Role use case."""

    identity: Identity
    events: list[DomainEvent]


class RevokeRole:
    """Orchestrates UC-007 — Revoke Role — start to finish.

    `Identity.revoke_role()` already enforces the one business rule that
    matters here beyond plain existence: an Identity can never be left
    with zero roles (`IdentityMustHaveAtLeastOneRoleError`, raised by the
    aggregate itself, not duplicated here). Revoking a role the identity
    doesn't currently hold is a no-op, same idempotent stance
    `assign_role()` takes the other direction.

    **Same known limitation as AssignRole** (see that use case's own
    docstring): `Role.__eq__` compares by `RoleId`, and self-registered
    identities hold their own throwaway `Role` object today, not this
    catalog's shared row — until Batch-39c retrofits registration, a
    role a self-registered identity actually holds may not be revocable
    through this endpoint by name alone, since the catalog's "Student"
    and that identity's own embedded "Student" are different `RoleId`s.
    """

    def __init__(
        self,
        *,
        identity_repository: IdentityRepository,
        role_repository: RoleRepository,
    ) -> None:
        """Initialize with the ports this use case depends on."""
        self._identity_repository = identity_repository
        self._role_repository = role_repository

    def execute(self, request: RevokeRoleRequest) -> RevokeRoleResult:
        """Revoke the named Role from the given Identity."""

        identity_id = IdentityId.from_string(request.identity_id)
        identity = self._identity_repository.find_by_id(identity_id)

        if identity is None:
            raise IdentityNotFoundError(f"No identity found with id '{identity_id}'.")

        role_name = RoleName.from_string(request.role_name)
        role = self._role_repository.find_by_name(role_name)

        if role is None:
            raise RoleNotFoundError(f"No role found named '{role_name}'.")

        identity.revoke_role(role)

        self._identity_repository.save(identity)

        events = identity.pull_domain_events()

        return RevokeRoleResult(identity=identity, events=events)
