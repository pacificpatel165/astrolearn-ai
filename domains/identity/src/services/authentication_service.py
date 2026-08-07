"""AuthenticationService Domain Service."""

from __future__ import annotations

from domains.identity.src.aggregates import Identity
from domains.identity.src.exceptions import InvalidCredentialsError
from domains.identity.src.repositories import IdentityRepository, PasswordHasher
from domains.identity.src.value_objects import Email


class AuthenticationService:
    """Enforces two of UC-003's three business rules: an Identity with this
    email must exist, and the supplied password must match its stored hash.

    Both failures raise the exact same InvalidCredentialsError, with the
    exact same message — deliberately. If "no such email" and "wrong
    password" produced distinguishable errors, a caller could use that
    difference to enumerate which emails are registered, one guess at a
    time. Collapsing them into one outcome is a real, low-cost security
    property, not just a code-cleanliness choice.

    The third rule — "Identity must be Active" — is intentionally *not*
    checked here. That invariant already lives on the aggregate itself:
    `Identity.record_login()` raises `InvalidIdentityStateError` when the
    identity isn't Active. `AuthenticateIdentity` (apps/identity) calls
    `record_login()` right after this service succeeds, so the rule is
    enforced exactly once, in the one place that already owned it, instead
    of being duplicated here.

    Depends on both IdentityRepository and PasswordHasher *ports*, injected
    through the constructor — the same ADR-001 discipline already
    established by EmailUniquenessChecker.
    """

    def __init__(
        self,
        repository: IdentityRepository,
        password_hasher: PasswordHasher,
    ) -> None:
        """Initialize with the ports this service depends on."""
        self._repository = repository
        self._password_hasher = password_hasher

    def authenticate(self, email: Email, plain_password: str) -> Identity:
        """Return the Identity matching email and plain_password.

        Raises:
            InvalidCredentialsError:
                If no Identity is registered under this email, or if
                plain_password doesn't match its stored hash.
        """
        identity = self._repository.find_by_email(email)

        if identity is None or not self._password_hasher.verify(
            plain_password, identity.password_hash
        ):
            raise InvalidCredentialsError("Invalid email or password.")

        return identity
