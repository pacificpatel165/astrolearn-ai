"""IdentityRegistered Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.identity.src.value_objects.actor_type import ActorType
from domains.identity.src.value_objects.email import Email
from domains.identity.src.value_objects.identity_id import IdentityId


@dataclass(frozen=True, slots=True)
class IdentityRegistered:
    """Published when a new Identity is registered."""

    identity_id: IdentityId
    email: Email
    actor_type: ActorType
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
