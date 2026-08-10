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


class RoleNotFoundError(IdentityDomainError):
    """Raised when a use case looks up a Role by name and finds none.

    Batch-39b: AssignRole/RevokeRole both resolve a Role by name (see
    RoleRepository's own docstring for why name, not id — that's what an
    Admin actually has in hand) before touching the Identity aggregate
    at all. Same reasoning as IdentityNotFoundError for why a precise
    "not found" is the right signal here, not a vaguer one: this is
    always a specific, known role name an Admin typed or selected, not
    an anonymous lookup with an enumeration risk to protect against.
    """


class InvalidCredentialsError(IdentityDomainError):
    """Raised when authentication fails — unknown email or wrong password.

    Deliberately used for *both* failure reasons (see
    AuthenticationService) rather than separate exceptions for "no such
    identity" and "wrong password": a caller that could tell the two
    apart could use that difference to enumerate which emails are
    registered.
    """


class InvalidPasswordPolicyError(IdentityDomainError):
    """Raised when a plaintext password doesn't satisfy the password
    policy (see PlainPassword). Distinct from InvalidPasswordHashError,
    which is about a malformed *hash*, not a plaintext that failed policy.
    """


class CurrentPasswordIncorrectError(IdentityDomainError):
    """Raised by Change Password when the supplied current password
    doesn't match the identity's stored hash.

    Not the same situation InvalidCredentialsError guards: that one hides
    *whether an email is registered at all* from an anonymous login
    attempt. Change Password already operates on a known, specific
    identity (the caller is presumed already authenticated), so there's no
    enumeration risk in saying precisely what went wrong.
    """


class RoleNotEligibleForSelfRegistrationError(IdentityDomainError):
    """Raised when a self-registering identity requests a role outside
    the safe self-serve allow-list (see RegisterIdentity's own
    docstring).

    Not the same problem InvalidRoleNameError guards: that one is about
    a role name failing basic structural validity (empty, too long).
    This one is about a *structurally valid* role name that a
    self-registering caller simply isn't allowed to grant themselves —
    Admin above all. Elevated roles are only ever assigned by an Admin
    after the fact (once real Role management exists), never claimed at
    signup.
    """


class NewPasswordMustDifferFromCurrentError(IdentityDomainError):
    """Raised by Change Password when the new password matches the
    current one.

    This can only be checked by verifying the new plaintext against the
    *old* stored hash (PasswordHasher.verify), never by comparing hashes
    for equality — bcrypt salts every hash, so two hashes of the same
    plaintext are essentially never equal.
    """
