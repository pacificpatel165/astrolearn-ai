from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from domains.identity.src.exceptions import InvalidLockMetadataError
from domains.identity.src.value_objects.lock_reason import LockReason


@dataclass(frozen=True, slots=True)
class LockMetadata:
    """
    Represents the current lock information of an Identity.
    """

    reason: LockReason
    locked_at: datetime
    locked_by: str

    def __post_init__(self) -> None:
        actor = self.locked_by.strip()

        if not actor:
            raise InvalidLockMetadataError("Locked by cannot be empty.")

        if len(actor) > 255:
            raise InvalidLockMetadataError("Locked by cannot exceed 255 characters.")

        if self.locked_at.tzinfo is None:
            raise InvalidLockMetadataError("locked_at must be timezone-aware.")

        object.__setattr__(self, "locked_by", actor)

    @property
    def is_system_lock(self) -> bool:
        return self.reason.is_system_lock

    @property
    def is_admin_lock(self) -> bool:
        return self.reason.is_admin_lock

    def __str__(self) -> str:
        return f"{self.reason} by {self.locked_by} at {self.locked_at.isoformat()}"
