"""ListPendingIdentities Use Case — Batch-25, apps/identity's Application layer.

The admin-approval model (agreed instead of email verification, since
this project has no SMTP infra) only works if an Admin has somewhere to
*see* what's waiting for review. Every self-registered identity lands in
PENDING_VERIFICATION (RegisterIdentity) regardless of which self-serve
role it claimed (Student/Parent/Teacher — Batch-23b); this use case is
how an Admin finds them.

Like GetIdentityDetails: no domain service (a plain status-filtered
lookup, the aggregate has nothing to decide), no `repository.save()`
(nothing mutated), no domain events (a query isn't a fact worth
recording).

Deliberately not parameterized by status yet, even though the repository
port (`find_by_status`) is general — "list pending identities" is the
one real, asked-for use case today. A more general "list identities by
status" use case is easy to add later if a second status-filtered view
is ever actually needed; guessing that shape now would be speculative.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.value_objects import IdentityStatus


@dataclass(frozen=True, slots=True)
class ListPendingIdentitiesResult:
    """Output for the List Pending Identities use case.

    No `events` field, same reasoning as GetIdentityDetailsResult — this
    is a query, nothing happened, nothing was recorded.
    """

    identities: list[Identity]


class ListPendingIdentities:
    """Orchestrates Batch-25 — List Pending Identities.

    No request object: unlike every other use case here, there is no
    caller-supplied input at all — "give me everyone currently
    PENDING_VERIFICATION" needs nothing but the fixed status to filter
    on, which is the use case's own concern, not something a caller
    should be able to vary.
    """

    def __init__(self, *, repository: IdentityRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self) -> ListPendingIdentitiesResult:
        """Return every Identity currently awaiting Admin approval."""

        identities = self._repository.find_by_status(
            IdentityStatus.PENDING_VERIFICATION
        )

        return ListPendingIdentitiesResult(identities=identities)
