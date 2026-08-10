"""ListAllIdentities Use Case — Batch-38c, apps/identity's Application layer.

Batch-25's ListPendingIdentities only ever answers "who's waiting for
approval" — that's PENDING_VERIFICATION and nothing else. Batch-37's
real-world testing surfaced the gap that leaves: once an identity is
ACTIVE, LOCKED, or DEACTIVATED, there was no endpoint at all to find it
again — Prashant had to fall back to a direct `psql` query just to find
a rejected identity's id. This use case is the "every identity,
whatever status it's in" view the upcoming admin dashboard (Batch-38d)
needs, so that gap closes through the actual application instead of a
database shell.

Like ListPendingIdentities: no domain service (a plain lookup, the
aggregate has nothing to decide), no `repository.save()` (nothing
mutated), no domain events (a query isn't a fact worth recording).
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.repositories import IdentityRepository


@dataclass(frozen=True, slots=True)
class ListAllIdentitiesResult:
    """Output for the List All Identities use case.

    No `events` field, same reasoning as ListPendingIdentitiesResult —
    this is a query, nothing happened, nothing was recorded.
    """

    identities: list[Identity]


class ListAllIdentities:
    """Orchestrates Batch-38c — List All Identities.

    No request object, same reasoning as ListPendingIdentities — "give
    me everyone" needs no caller-supplied input at all.
    """

    def __init__(self, *, repository: IdentityRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self) -> ListAllIdentitiesResult:
        """Return every Identity, regardless of status."""

        identities = self._repository.find_all()

        return ListAllIdentitiesResult(identities=identities)
