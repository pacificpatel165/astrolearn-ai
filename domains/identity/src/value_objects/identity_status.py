"""
Identity Status Value Object.

Represents the lifecycle state of an Identity aggregate.
"""

from __future__ import annotations

from enum import StrEnum


class IdentityStatus(StrEnum):
    """Represents the lifecycle state of an Identity.

    Attributes:
        PENDING:
            Identity has been created but is not yet active.

        ACTIVE:
            Identity is active and can access the system.

        LOCKED:
            Identity is temporarily locked.

        DISABLED:
            Identity has been disabled by the system or administrator.

    """

    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    LOCKED = "LOCKED"
    DISABLED = "DISABLED"

    def __str__(self) -> str:
        """Return the status as a string."""
        return self.value
