"""ActivateIdentity Use Case — UC-009, apps/identity's Application layer."""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.events import DomainEvent
from domains.identity.src.exceptions import IdentityNotFoundError
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.value_objects import IdentityId


@dataclass(frozen=True, slots=True)
class ActivateIdentityRequest:
    """Input for the Activate Identity use case."""

    identity_id: str


@dataclass(frozen=True, slots=True)
class ActivateIdentityResult:
    """Output for the Activate Identity use case."""

    identity: Identity
    events: list[DomainEvent]


class ActivateIdentity:
    """Orchestrates UC-009 — Activate Identity — start to finish.

    Simpler than RegisterIdentity or AuthenticateIdentity, and
    deliberately has no domain service backing it: "does an identity with
    this id exist" isn't cross-aggregate business logic the way "is this
    email unique" or "do these credentials match" are — it's a plain
    existence check every by-id operation needs, so it's handled directly
    here rather than promoted to a service. `Identity.activate()` itself
    already carries every real business rule (no-op if already Active,
    reject if Locked); this use case only finds the aggregate, calls it,
    and persists the result.
    """

    def __init__(self, *, repository: IdentityRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self, request: ActivateIdentityRequest) -> ActivateIdentityResult:
        """Activate the Identity with the given id."""

        identity_id = IdentityId.from_string(request.identity_id)

        identity = self._repository.find_by_id(identity_id)

        if identity is None:
            raise IdentityNotFoundError(f"No identity found with id '{identity_id}'.")

        identity.activate()

        self._repository.save(identity)

        events = identity.pull_domain_events()

        return ActivateIdentityResult(identity=identity, events=events)
