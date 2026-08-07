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


class InvalidCredentialsError(IdentityDomainError):
    """Raised when authentication fails — unknown email or wrong password.

    Deliberately used for *both* failure reasons (see
    AuthenticationService) rather than separate exceptions for "no such
    identity" and "wrong password": a caller that could tell the two
    apart could use that difference to enumerate which emails are
    registered.
    """
