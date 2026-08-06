"""
Identity Status Value Object.

Represents the lifecycle state of an Identity aggregate.
"""

from __future__ import annotations

from enum import StrEnum


class IdentityStatus(StrEnum):
    """Represents the lifecycle state of an Identity.

    Attributes:
        PENDING_VERIFICATION:
            Identity has been created but is not yet active.

        ACTIVE:
            Identity is active and can access the system.

        LOCKED:
            Identity is temporarily locked.

        DEACTIVATED:
            Identity has been deactivated by the system or administrator.

    """

    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    ACTIVE = "ACTIVE"
    LOCKED = "LOCKED"
    DEACTIVATED = "DEACTIVATED"

    def __str__(self) -> str:
        """Return the status as a string."""
        return self.value
