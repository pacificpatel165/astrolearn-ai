"""PasswordChanged Domain Event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from domains.identity.src.value_objects.identity_id import IdentityId


@dataclass(frozen=True, slots=True)
class PasswordChanged:
    """Published when an Identity's password is changed.

    Deliberately carries no credential material — Invariant 6 in
    DOMAIN_MODEL.md requires that credentials never leave the Identity
    aggregate, and that guarantee only holds if the event announcing the
    change doesn't itself smuggle the new hash out to every subscriber.
    """

    identity_id: IdentityId
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
