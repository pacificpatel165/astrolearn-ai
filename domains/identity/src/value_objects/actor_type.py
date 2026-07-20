"""
Actor Type Value Object.

Represents the type of actor associated with an Identity aggregate.
"""

from __future__ import annotations

from enum import StrEnum


class ActorType(StrEnum):
    """Represents the type of actor associated with an Identity.

    Attributes:
        USER:
            Human identity.

        SERVICE:
            Machine or application identity.

        SYSTEM:
            Internal system identity.
    """

    USER = "USER"
    SERVICE = "SERVICE"
    SYSTEM = "SYSTEM"

    def __str__(self) -> str:
        """Return the actor type as a string."""
        return self.value
