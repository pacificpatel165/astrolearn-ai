"""EmailChanged Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.identity.src.value_objects.email import Email
from domains.identity.src.value_objects.identity_id import IdentityId


@dataclass(frozen=True, slots=True)
class EmailChanged:
    """Published when an Identity's email address changes."""

    identity_id: IdentityId
    new_email: Email
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
