"""GetIdentityDetails Use Case — UC-011, apps/identity's Application layer.

The only read-only use case built so far, and it shows: no domain
service (a plain by-id lookup, same reasoning as ActivateIdentity/
LockIdentity — the aggregate has nothing to decide, it's just looked up),
no `repository.save()` (nothing is ever mutated), and no domain events
(nothing happened; a query isn't a fact worth recording).

**Known simplification, tracked not hidden:** UC-011 in `USE_CASES.md`
calls its output "Identity Summary," hinting at a slimmer read-model
projection rather than the full aggregate. This returns the full
`Identity` aggregate instead, matching every other use case's result
shape here. A real projection is worth building once something actually
consumes it (Story 04's API layer deciding what to serialize back to a
caller) rather than guessing its shape now.

**Also tracked, not enforced:** UC-011's second business rule, "Caller
must be authorized," has no way to be checked yet — there's no
authenticated-caller/session concept anywhere in the codebase (that's
Story 04's job). This use case only enforces "Identity must exist."
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.exceptions import IdentityNotFoundError
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.value_objects import IdentityId


@dataclass(frozen=True, slots=True)
class GetIdentityDetailsRequest:
    """Input for the Get Identity Details use case."""

    identity_id: str


@dataclass(frozen=True, slots=True)
class GetIdentityDetailsResult:
    """Output for the Get Identity Details use case.

    No `events` field, unlike every other use case's result here —
    deliberately: this is a query, nothing was recorded because nothing
    happened.
    """

    identity: Identity


class GetIdentityDetails:
    """Orchestrates UC-011 — Get Identity Details.

    The simplest use case in the vertical: find by id, or raise. No
    domain service, no persistence write, no events to drain.
    """

    def __init__(self, *, repository: IdentityRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self, request: GetIdentityDetailsRequest) -> GetIdentityDetailsResult:
        """Return the Identity with the given id."""

        identity_id = IdentityId.from_string(request.identity_id)

        identity = self._repository.find_by_id(identity_id)

        if identity is None:
            raise IdentityNotFoundError(f"No identity found with id '{identity_id}'.")

        return GetIdentityDetailsResult(identity=identity)
