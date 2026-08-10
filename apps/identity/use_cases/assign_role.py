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

    **Known limitation, tracked not hidden:** `Role.__eq__` compares by
    `RoleId`, not by name — and `RegisterIdentity` still constructs a
    fresh, throwaway `Role` inline on every self-registration (Batch-39c
    is what retrofits it to look up this same shared catalog instead,
    not yet done as of this batch). Until that retrofit lands, assigning
    the catalog's "Student" role to an identity that self-registered as
    Student adds a *second*, distinct role that happens to share the
    name "Student", rather than recognizing it as already held — the
    no-op guard above only catches genuine re-assignment of the exact
    same catalog row. Resolves itself once Batch-39c ships; noted here
    so it isn't a silent surprise before then.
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
