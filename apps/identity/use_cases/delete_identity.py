"""DeleteIdentity Use Case — Batch-37, apps/identity's Application layer.

Not a numbered use case in USE_CASES.md's original catalogue — it exists
because of a real gap Batch-35's reject action surfaced, not because it
was planned ahead of time. See MASTER_PROGRESS.md's Batch-35/37 entries
for the fuller state-machine reasoning; the short version: a rejected
(DEACTIVATED) identity permanently occupies its email address with no
way for that person to try again, and IdentityRepository had no
`delete()` at all — its own docstring predicted this exact situation
("added when a real use case needs it, not speculatively").
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.exceptions import (
    IdentityNotFoundError,
    InvalidIdentityStateError,
)
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.value_objects import IdentityId, IdentityStatus

# The only two states deletion is ever allowed from. Deliberately not a
# method on Identity itself (the aggregate doesn't delete itself — see
# IdentityRepository.delete()'s own docstring), and deliberately not
# permissive like deactivate() (which works from any status): unlike
# deactivation, deletion is irreversible, so ACTIVE and LOCKED identities
# must be deactivated first — a state that already exists — rather than
# skipping straight to gone. This isn't an arbitrary restriction: every
# path to DEACTIVATED already exists in the state machine (including
# LOCKED -> DEACTIVATED, since deactivate() has no precondition), so
# nothing is actually blocked, just routed through one extra, honest step.
_DELETABLE_STATUSES: frozenset[IdentityStatus] = frozenset(
    {IdentityStatus.PENDING_VERIFICATION, IdentityStatus.DEACTIVATED}
)


@dataclass(frozen=True, slots=True)
class DeleteIdentityRequest:
    """Input for the Delete Identity use case."""

    identity_id: str


class DeleteIdentity:
    """Permanently removes an Identity — Pending or Deactivated only.

    No `*Result` dataclass, unlike every other use case in this package:
    there's no aggregate left to hand back once this succeeds, and no
    domain events either (deletion isn't a state transition Identity
    itself records — the aggregate ceases to exist, it doesn't emit an
    event about it). `execute()` returning `None` reflects that honestly
    instead of inventing an empty result shape to match the others.
    """

    def __init__(self, *, repository: IdentityRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self, request: DeleteIdentityRequest) -> None:
        """Delete the Identity with the given id.

        Raises:
            IdentityNotFoundError: no Identity exists with this id.
            InvalidIdentityStateError: the Identity exists but isn't
                PENDING_VERIFICATION or DEACTIVATED — must be deactivated
                first.
        """

        identity_id = IdentityId.from_string(request.identity_id)

        identity = self._repository.find_by_id(identity_id)

        if identity is None:
            raise IdentityNotFoundError(f"No identity found with id '{identity_id}'.")

        if identity.status not in _DELETABLE_STATUSES:
            raise InvalidIdentityStateError(
                f"Cannot delete an identity with status '{identity.status.value}'. "
                "Only PENDING_VERIFICATION or DEACTIVATED identities can be "
                "deleted — deactivate this identity first."
            )

        self._repository.delete(identity_id)
