"""IdentityDeactivated Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.identity.src.value_objects.identity_id import IdentityId


@dataclass(frozen=True, slots=True)
class IdentityDeactivated:
    """Published when an Identity is permanently deactivated."""

    identity_id: IdentityId
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
