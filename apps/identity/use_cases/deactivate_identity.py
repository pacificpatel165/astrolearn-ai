"""DeactivateIdentity Use Case — UC-010, apps/identity's Application layer."""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.events import DomainEvent
from domains.identity.src.exceptions import IdentityNotFoundError
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.value_objects import IdentityId


@dataclass(frozen=True, slots=True)
class DeactivateIdentityRequest:
    """Input for the Deactivate Identity use case."""

    identity_id: str


@dataclass(frozen=True, slots=True)
class DeactivateIdentityResult:
    """Output for the Deactivate Identity use case."""

    identity: Identity
    events: list[DomainEvent]


class DeactivateIdentity:
    """Orchestrates UC-010 — Deactivate Identity — start to finish.

    Same minimal shape as ActivateIdentity/LockIdentity/UnlockIdentity: no
    domain service, since deactivating doesn't need anything beyond the
    aggregate's own state. Unlike Lock, `Identity.deactivate()` has no
    "must currently be X" precondition — it works from any status
    (Pending, Active, or Locked) straight to Deactivated, and no-ops if
    already Deactivated. That's a real, deliberate difference from
    `lock()` (Active-only) worth noticing, not a gap: deactivation reads
    as a terminal, administrative action that should always be possible,
    unlike locking, which only makes sense against something currently
    live.
    """

    def __init__(self, *, repository: IdentityRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self, request: DeactivateIdentityRequest) -> DeactivateIdentityResult:
        """Deactivate the Identity with the given id."""

        identity_id = IdentityId.from_string(request.identity_id)

        identity = self._repository.find_by_id(identity_id)

        if identity is None:
            raise IdentityNotFoundError(f"No identity found with id '{identity_id}'.")

        identity.deactivate()

        self._repository.save(identity)

        events = identity.pull_domain_events()

        return DeactivateIdentityResult(identity=identity, events=events)
