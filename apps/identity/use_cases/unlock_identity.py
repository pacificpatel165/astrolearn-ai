"""UnlockIdentity Use Case — companion to UC-008, apps/identity's
Application layer.

Not its own numbered use case in `USE_CASES.md`'s catalogue — worth
naming honestly rather than inventing a UC number that isn't there. It
exists because `Identity.activate()` explicitly refuses a Locked identity
("Locked identity must be unlocked before activation."), so without this,
`LockIdentity` would have no companion capable of ever reversing it
through the application layer — a real usability gap, the same kind
`ActivateIdentity` closed for Register in Batch-11.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.events import DomainEvent
from domains.identity.src.exceptions import IdentityNotFoundError
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.value_objects import IdentityId


@dataclass(frozen=True, slots=True)
class UnlockIdentityRequest:
    """Input for the Unlock Identity use case."""

    identity_id: str


@dataclass(frozen=True, slots=True)
class UnlockIdentityResult:
    """Output for the Unlock Identity use case."""

    identity: Identity
    events: list[DomainEvent]


class UnlockIdentity:
    """Restores a Locked Identity to Active.

    Same minimal shape as ActivateIdentity: no domain service, since
    "does this id exist" isn't cross-aggregate business logic.
    `Identity.unlock()` already carries the real rule (no-op unless
    currently Locked).
    """

    def __init__(self, *, repository: IdentityRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self, request: UnlockIdentityRequest) -> UnlockIdentityResult:
        """Unlock the Identity with the given id."""

        identity_id = IdentityId.from_string(request.identity_id)

        identity = self._repository.find_by_id(identity_id)

        if identity is None:
            raise IdentityNotFoundError(f"No identity found with id '{identity_id}'.")

        identity.unlock()

        self._repository.save(identity)

        events = identity.pull_domain_events()

        return UnlockIdentityResult(identity=identity, events=events)
