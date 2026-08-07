from __future__ import annotations

from enum import StrEnum, unique

from domains.identity.src.exceptions import InvalidLockReasonError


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

    @classmethod
    def from_string(cls, value: str) -> "LockReason":
        """Create a LockReason from a string, raising the domain's own
        exception rather than letting a plain ValueError escape.

        `LockReason(value)` (direct enum construction) still works and
        still raises `ValueError` on an invalid value — that's Python's
        own enum behavior and existing tests rely on it. `from_string` is
        the boundary-facing entry point use cases should call instead, the
        same way `RoleName.from_string`/`Email.from_string` are, so that a
        caller passing a bad string from outside the domain (e.g. a future
        API request body) gets `InvalidLockReasonError` — a domain
        exception `IdentityDomainError` handlers already know about —
        instead of a raw stdlib `ValueError` leaking out of the domain.
        """
        try:
            return cls(value)
        except ValueError as exc:
            raise InvalidLockReasonError(
                f"'{value}' is not a valid LockReason."
            ) from exc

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
