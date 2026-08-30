"""DisplayNameChanged Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.identity.src.value_objects.display_name import DisplayName
from domains.identity.src.value_objects.identity_id import IdentityId


@dataclass(frozen=True, slots=True)
class DisplayNameChanged:
    """Published when an Identity's display name changes."""

    identity_id: IdentityId
    new_display_name: DisplayName
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
