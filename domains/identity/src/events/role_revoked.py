"""RoleRevoked Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.identity.src.value_objects.identity_id import IdentityId
from domains.identity.src.value_objects.role_id import RoleId


@dataclass(frozen=True, slots=True)
class RoleRevoked:
    """Published when a Role is revoked from an Identity."""

    identity_id: IdentityId
    role_id: RoleId
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
