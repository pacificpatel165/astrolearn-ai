"""ChangeDisplayName Use Case — Session 3, Batch 16, apps/identity's
Application layer.

Same shape as ChangePassword (UC-004): find the aggregate, delegate the
real decision to the domain, persist, return whatever events came out.
No domain service here, unlike ChangePassword — there's no "must differ
from current" or "must verify current value" rule for a display name
(see `Identity.change_display_name()`'s own docstring), so this use
case only needs the repository.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.events import DomainEvent
from domains.identity.src.exceptions import IdentityNotFoundError
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.value_objects import DisplayName, IdentityId


@dataclass(frozen=True, slots=True)
class ChangeDisplayNameRequest:
    """Input for the Change Display Name use case."""

    identity_id: str
    display_name: str


@dataclass(frozen=True, slots=True)
class ChangeDisplayNameResult:
    """Output for the Change Display Name use case."""

    identity: Identity
    events: list[DomainEvent]


class ChangeDisplayName:
    """Orchestrates Session 3, Batch 16's Change Display Name use case.

    Shared by both HTTP entry points (self-service
    POST /identities/me/change-display-name and Admin-only
    POST /identities/{identity_id}/change-display-name) — the access
    control distinction between them lives at the HTTP layer (which
    identity_id gets resolved and passed in), not here, matching this
    codebase's established convention for other dual-access use cases.
    """

    def __init__(self, *, repository: IdentityRepository) -> None:
        """Initialize with the port this use case needs."""
        self._repository = repository

    def execute(self, request: ChangeDisplayNameRequest) -> ChangeDisplayNameResult:
        """Change the display name of the Identity with the given id."""

        identity_id = IdentityId.from_string(request.identity_id)

        identity = self._repository.find_by_id(identity_id)

        if identity is None:
            raise IdentityNotFoundError(f"No identity found with id '{identity_id}'.")

        display_name = DisplayName.from_string(request.display_name)

        identity.change_display_name(display_name)

        self._repository.save(identity)

        events = identity.pull_domain_events()

        return ChangeDisplayNameResult(identity=identity, events=events)
