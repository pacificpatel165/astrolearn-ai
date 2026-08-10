"""Domain-exception -> HTTP-response translation, one seam, same idea as
infrastructure/exceptions/translation.py's boundary-translator pattern.

Registered once on the FastAPI app for the whole `IdentityDomainError`
hierarchy (see main.py), rather than every router catching exceptions
itself — a router's job is orchestration, not deciding what HTTP status a
business rule violation deserves.

Status choices, and why:
- EmailAlreadyRegisteredError -> 409 Conflict: the request is well-formed,
  it conflicts with existing state.
- IdentityNotFoundError -> 404 Not Found: acting on a specific, known id
  that doesn't exist — no enumeration risk to protect (see the
  exception's own docstring), so a precise 404 is the honest answer.
- InvalidCredentialsError -> 401 Unauthorized: deliberately the *same*
  status/body regardless of whether the email exists — that collapsing
  is the whole point of this exception (see its docstring); the HTTP
  layer must not undo it by leaking a different status for "no such
  email" vs "wrong password".
- CurrentPasswordIncorrectError -> 401 Unauthorized: wrong credential
  supplied for a known identity.
- InvalidPasswordPolicyError, InvalidLockReasonError,
  NewPasswordMustDifferFromCurrentError,
  RoleNotEligibleForSelfRegistrationError -> 422 Unprocessable Entity: the
  request was well-formed JSON but the *value* fails a domain rule.
  (RoleNotEligibleForSelfRegistrationError is defense-in-depth here —
  `SelfServeRole` at the schema boundary already keeps "Admin" out with
  its own 422, so this mapping mostly matters for callers that bypass
  the schema, e.g. a future script calling RegisterIdentity directly.)
- InvalidIdentityStateError -> 409 Conflict: the operation is valid in
  general but not for this identity's current state (e.g. activating a
  Locked identity).
- Anything else under IdentityDomainError -> 400 Bad Request: a safe
  fallback so a newly added domain exception doesn't crash the app with
  an unhandled 500 before someone remembers to add it here.
"""

from __future__ import annotations

from fastapi import Request, status
from fastapi.responses import JSONResponse

from domains.identity.src.exceptions import (
    CurrentPasswordIncorrectError,
    EmailAlreadyRegisteredError,
    IdentityMustHaveAtLeastOneRoleError,
    IdentityNotFoundError,
    InvalidCredentialsError,
    InvalidIdentityStateError,
    InvalidLockReasonError,
    InvalidPasswordPolicyError,
    NewPasswordMustDifferFromCurrentError,
    RoleNotEligibleForSelfRegistrationError,
    RoleNotFoundError,
)

_STATUS_BY_EXCEPTION: dict[type[Exception], int] = {
    EmailAlreadyRegisteredError: status.HTTP_409_CONFLICT,
    IdentityNotFoundError: status.HTTP_404_NOT_FOUND,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    CurrentPasswordIncorrectError: status.HTTP_401_UNAUTHORIZED,
    InvalidPasswordPolicyError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidLockReasonError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    NewPasswordMustDifferFromCurrentError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RoleNotEligibleForSelfRegistrationError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidIdentityStateError: status.HTTP_409_CONFLICT,
    # Batch-39b: RoleNotFoundError is a lookup miss, same reasoning as
    # IdentityNotFoundError -> 404 (a specific, known role name an Admin
    # typed/selected, no enumeration risk to protect). Revoking the last
    # role an Identity holds is a state-invariant conflict, same family
    # as InvalidIdentityStateError -> 409, not a malformed request.
    RoleNotFoundError: status.HTTP_404_NOT_FOUND,
    IdentityMustHaveAtLeastOneRoleError: status.HTTP_409_CONFLICT,
}


async def identity_domain_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Translate any IdentityDomainError into an HTTP response.

    Typed as `Exception`, not `IdentityDomainError`, purely to satisfy
    Starlette's `add_exception_handler` signature — `ExceptionHandler` is
    contravariant in its exception parameter, so a handler registered for
    a *specific* exception type is a type error even though, at runtime,
    Starlette only ever calls this with an `IdentityDomainError` (it's
    registered against that class in main.py). The body doesn't rely on
    any `IdentityDomainError`-specific attribute, so the wider type costs
    nothing here.

    Looks up the exact exception type first, falling back to 400 for any
    IdentityDomainError subclass not explicitly mapped above.
    """
    status_code = _STATUS_BY_EXCEPTION.get(type(exc), status.HTTP_400_BAD_REQUEST)

    return JSONResponse(
        status_code=status_code,
        content={"detail": str(exc) or exc.__class__.__name__},
    )
