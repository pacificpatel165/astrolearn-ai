"""AssignRole Use Case — UC-006, apps/identity's Application layer.

Batch-39b: the use case Batch-39a's RoleRepository was built to unblock
— USE_CASES.md has had UC-006 marked "Pending — needs a real
RoleRepository" since that doc existed.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.events import DomainEvent
from domains.identity.src.exceptions import IdentityNotFoundError, RoleNotFoundError
from domains.identity.src.repositories import IdentityRepository, RoleRepository
from domains.identity.src.value_objects import IdentityId, RoleName


@dataclass(frozen=True, slots=True)
class AssignRoleRequest:
    """Input for the Assign Role use case.

    `role_name`, not a role id: an Admin picks a role by the name they
    recognize ("Teacher"), never by an opaque id they'd have to look up
    first — same reasoning RoleRepository.find_by_name's own docstring
    already gives.
    """

    identity_id: str
    role_name: str


@dataclass(frozen=True, slots=True)
class AssignRoleResult:
    """Output for the Assign Role use case."""

    identity: Identity
    events: list[DomainEvent]


class AssignRole:
    """Orchestrates UC-006 — Assign Role — start to finish.

    Two lookups, not one: unlike DeactivateIdentity/LockIdentity (act on
    an Identity alone), this also has to resolve *which* Role is being
    granted. UC-006's spec'd business rules ("Role must exist", "Identity
    must exist", "duplicate role assignment is not allowed") split across
    exactly where each already lives: existence is this use case's job
    (either repository can return None); duplicate-assignment is
    `Identity.assign_role()`'s own no-op guard — assigning an
    already-held role is silently a no-op, not an error, the same
    idempotent stance the rest of the aggregate takes toward repeat
    actions (deactivate(), unlock(), etc.).

    **Resolved as of Batch-39c:** `Role.__eq__` compares by `RoleId`, not
    by name, which used to matter here — `RegisterIdentity` briefly built
    a fresh, throwaway `Role` inline on every self-registration, so
    assigning the catalog's "Student" role to a self-registered Student
    would have added a second, distinct role sharing the same name
    rather than recognizing it as already held. Batch-39c retrofitted
    `RegisterIdentity` to look up (and, on first use, seed) this same
    shared catalog by name, so self-registered identities now hold the
    exact same `RoleId` this use case resolves — the no-op guard above
    now catches genuine re-assignment correctly in every case, not just
    ones an Admin created directly.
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

    def execute(self, request: AssignRoleRequest) -> AssignRoleResult:
        """Assign the named Role to the given Identity."""

        identity_id = IdentityId.from_string(request.identity_id)
        identity = self._identity_repository.find_by_id(identity_id)

        if identity is None:
            raise IdentityNotFoundError(f"No identity found with id '{identity_id}'.")

        role_name = RoleName.from_string(request.role_name)
        role = self._role_repository.find_by_name(role_name)

        if role is None:
            raise RoleNotFoundError(f"No role found named '{role_name}'.")

        identity.assign_role(role)

        self._identity_repository.save(identity)

        events = identity.pull_domain_events()

        return AssignRoleResult(identity=identity, events=events)
