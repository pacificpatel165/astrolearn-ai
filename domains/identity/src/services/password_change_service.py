"""PasswordChangeService Domain Service."""

from __future__ import annotations

from domains.identity.src.aggregates import Identity
from domains.identity.src.exceptions import (
    CurrentPasswordIncorrectError,
    NewPasswordMustDifferFromCurrentError,
)
from domains.identity.src.repositories import PasswordHasher
from domains.identity.src.value_objects import PasswordHash, PlainPassword


class PasswordChangeService:
    """Enforces UC-004's two credential-related business rules: the
    supplied current password must actually match, and the new password
    must not be the same as the current one.

    Unlike EmailUniquenessChecker and AuthenticationService, this service
    doesn't need the IdentityRepository — Change Password already has the
    Identity in hand (looked up by id in the use case) before this runs,
    so only PasswordHasher is injected.

    Deliberately returns the new PasswordHash rather than mutating the
    Identity itself: recording the state change and the PasswordChanged
    event is `Identity.change_password()`'s job, already built in
    Batch-04. This service's only responsibility is deciding whether a
    password change is *allowed* and, if so, producing the hash for it —
    matching RegisterIdentity's pattern of the use case itself calling
    `Identity.create()`/`identity.change_password()`, not a service doing
    it on the aggregate's behalf.
    """

    def __init__(self, password_hasher: PasswordHasher) -> None:
        """Initialize with the hashing port this service depends on."""
        self._password_hasher = password_hasher

    def prepare_new_password_hash(
        self,
        identity: Identity,
        current_password: str,
        new_password: PlainPassword,
    ) -> PasswordHash:
        """Validate a password change and return the new PasswordHash.

        Raises:
            CurrentPasswordIncorrectError:
                If current_password doesn't match identity's stored hash.
            NewPasswordMustDifferFromCurrentError:
                If new_password is the same as the current password.
        """
        if not self._password_hasher.verify(current_password, identity.password_hash):
            raise CurrentPasswordIncorrectError("Current password is incorrect.")

        # Must compare by re-verifying against the *old* hash, never by
        # comparing two hashes for equality — bcrypt salts every hash, so
        # hashing the same plaintext twice produces two different values
        # that both still verify. A hash-equality check would never once
        # catch a reused password.
        if self._password_hasher.verify(new_password.value, identity.password_hash):
            raise NewPasswordMustDifferFromCurrentError(
                "New password must differ from the current password."
            )

        return self._password_hasher.hash(new_password.value)
