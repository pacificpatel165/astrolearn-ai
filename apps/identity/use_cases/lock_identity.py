"""LockIdentity Use Case — UC-008, apps/identity's Application layer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from domains.identity.src.aggregates import Identity
from domains.identity.src.events import DomainEvent
from domains.identity.src.exceptions import IdentityNotFoundError
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.value_objects import IdentityId, LockMetadata, LockReason


@dataclass(frozen=True, slots=True)
class LockIdentityRequest:
    """Input for the Lock Identity use case."""

    identity_id: str
    reason: str
    locked_by: str


@dataclass(frozen=True, slots=True)
class LockIdentityResult:
    """Output for the Lock Identity use case."""

    identity: Identity
    events: list[DomainEvent]


class LockIdentity:
    """Orchestrates UC-008 — Lock Identity — start to finish.

    `locked_at` is set here, to the moment this use case runs — never
    taken from the caller. When a lock happened isn't something a caller
    should get to assert; it's a fact this use case produces.

    Every real rule (only Active identities can be locked, locking twice
    is a no-op) already lives on `Identity.lock()`. This use case's own
    job is just turning `request.reason` into a validated `LockReason`
    (`InvalidLockReasonError` if it isn't one) and building the
    `LockMetadata` value object `lock()` expects.
    """

    def __init__(self, *, repository: IdentityRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self, request: LockIdentityRequest) -> LockIdentityResult:
        """Lock the Identity with the given id."""

        identity_id = IdentityId.from_string(request.identity_id)

        identity = self._repository.find_by_id(identity_id)

        if identity is None:
            raise IdentityNotFoundError(f"No identity found with id '{identity_id}'.")

        metadata = LockMetadata(
            reason=LockReason.from_string(request.reason),
            locked_at=datetime.now(UTC),
            locked_by=request.locked_by,
        )

        identity.lock(metadata)

        self._repository.save(identity)

        events = identity.pull_domain_events()

        return LockIdentityResult(identity=identity, events=events)
