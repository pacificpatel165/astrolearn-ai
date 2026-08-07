from __future__ import annotations


class IdentityDomainError(Exception):
    """Base exception for all Identity Domain errors."""


class InvalidLockReasonError(IdentityDomainError):
    """Raised when an invalid lock reason is provided."""


class InvalidLockMetadataError(IdentityDomainError):
    """Raised when lock metadata is invalid."""


class InvalidIdentityStateError(IdentityDomainError):
    """Raised when an invalid identity state transition is attempted."""


class IdentityMustHaveAtLeastOneRoleError(IdentityDomainError):
    """Raised when an operation would leave an Identity without any role."""


class EmailAlreadyRegisteredError(IdentityDomainError):
    """Raised when an email is already associated with an existing Identity."""


class IdentityNotFoundError(IdentityDomainError):
    """Raised when a use case looks up an Identity by id and finds none.

    Distinct from InvalidCredentialsError: that one deliberately hides
    whether an email is registered (a login attempt shouldn't leak that).
    This one is for operations that already have a specific, known id to
    act on — an administrator activating/locking/looking up a particular
    identity — where there's no enumeration risk to protect against, so a
    precise "not found" is the more useful signal.
    """


class InvalidCredentialsError(IdentityDomainError):
    """Raised when authentication fails — unknown email or wrong password.

    Deliberately used for *both* failure reasons (see
    AuthenticationService) rather than separate exceptions for "no such
    identity" and "wrong password": a caller that could tell the two
    apart could use that difference to enumerate which emails are
    registered.
    """
