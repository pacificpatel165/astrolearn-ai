"""IdentityLocked Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.identity.src.value_objects.identity_id import IdentityId
from domains.identity.src.value_objects.lock_reason import LockReason


@dataclass(frozen=True, slots=True)
class IdentityLocked:
    """Published when an Identity is locked.

    Carries `reason` and `locked_by` (rather than just the fact of being
    locked) because the Identity domain models locking with a single
    LOCKED status plus a LockReason value object, instead of a separate
    status per cause — see DOMAIN_MODEL.md's design decision. Consumers
    that care why an identity was locked need that detail on the event
    itself, since the aggregate's LockMetadata never leaves the aggregate.
    """

    identity_id: IdentityId
    reason: LockReason
    locked_by: str
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
