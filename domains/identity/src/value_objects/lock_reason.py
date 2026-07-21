from __future__ import annotations

from enum import StrEnum, unique


@unique
class LockReason(StrEnum):
    """
    Represents the business reason why an Identity is locked.

    A LockReason is a closed set of domain-defined values.
    Using StrEnum provides:
      - Type safety
      - Readability
      - Easy persistence
      - Easy JSON serialization
    """

    SYSTEM_TOO_MANY_FAILED_LOGIN_ATTEMPTS = "SYSTEM_TOO_MANY_FAILED_LOGIN_ATTEMPTS"

    SYSTEM_SUSPICIOUS_ACTIVITY = "SYSTEM_SUSPICIOUS_ACTIVITY"

    SYSTEM_MFA_FAILURE = "SYSTEM_MFA_FAILURE"

    ADMIN_SECURITY_ACTION = "ADMIN_SECURITY_ACTION"

    @property
    def is_system_lock(self) -> bool:
        """
        Returns True if the lock was generated automatically
        by the system.
        """
        return self.value.startswith("SYSTEM_")

    @property
    def is_admin_lock(self) -> bool:
        """
        Returns True if the lock was manually applied
        by an administrator.
        """
        return self.value.startswith("ADMIN_")
