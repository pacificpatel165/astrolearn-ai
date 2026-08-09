"""Request/response schemas for Identity endpoints."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from pydantic import BaseModel, EmailStr, Field

from domains.identity.src.value_objects import ActorType, LockReason

if TYPE_CHECKING:
    from domains.identity.src.aggregates import Identity


class SelfServeRole(StrEnum):
    """The closed set of roles choosable at self-registration — Batch-23b.

    Deliberately a *separate* enum from the domain's `RoleName` (which
    stays free text, since an Admin can grant arbitrary roles once real
    Role management exists) and from `apps.identity.use_cases
    .register_identity.SELF_SERVE_ROLES` (the use case's own plain-string
    allow-list, checked again there as the real enforcement — this enum
    only makes the *safe* subset visible in the OpenAPI schema and
    rejects anything else, including "Admin", with an automatic 422
    before the request even reaches the use case).
    """

    STUDENT = "Student"
    PARENT = "Parent"
    TEACHER = "Teacher"


class RegisterIdentityRequestSchema(BaseModel):
    """HTTP request body for POST /identities."""

    email: EmailStr
    password: str = Field(min_length=1)
    actor_type: ActorType = ActorType.USER
    requested_role: SelfServeRole = SelfServeRole.STUDENT


class AuthenticateIdentityRequestSchema(BaseModel):
    """HTTP request body for POST /identities/authenticate.

    No password min_length here (unlike registration) — a login attempt
    with a too-short password should still fail as "wrong credentials"
    (401, via InvalidCredentialsError), not "malformed request" (422).
    Only the *policy* side (registering/changing to a weak password)
    belongs at the schema/domain boundary; a login attempt is just
    "does this match what's stored."
    """

    email: EmailStr
    password: str


class LockIdentityRequestSchema(BaseModel):
    """HTTP request body for POST /identities/{identity_id}/lock.

    `reason` typed as the domain's own `LockReason` enum (same reasoning
    as `RegisterIdentityRequestSchema.actor_type`) — FastAPI/Pydantic
    rejects a value outside the closed set with a 422 automatically,
    before `LockIdentity.execute()` ever runs. No `locked_at` field: the
    use case sets that itself to "now", never trusting a caller-supplied
    timestamp (see LockIdentity's own docstring).
    """

    reason: LockReason
    locked_by: str = Field(min_length=1)


class ChangePasswordRequestSchema(BaseModel):
    """HTTP request body for POST /identities/{identity_id}/change-password.

    Same asymmetry as registration vs. login: `current_password` has no
    `min_length` (it's being *presented*, like a login password — a wrong
    one should read as 401 CurrentPasswordIncorrectError, not a 422); the
    real policy check (min length, and "must differ from current") is
    still enforced by the domain via `PlainPassword.from_string()` and
    `PasswordChangeService`, not duplicated here. `min_length=1` on
    `new_password` only rules out an empty string at the schema boundary,
    the same reasoning `RegisterIdentityRequestSchema.password` uses.
    """

    current_password: str
    new_password: str = Field(min_length=1)


class IdentityResponseSchema(BaseModel):
    """HTTP response body representing an Identity.

    A deliberately thin projection (id, email, actor_type, status,
    created_at) — not the full aggregate. UC-011's own docstring already
    flags that a real "Identity Summary" read-model is still owed; this
    is that projection's first, minimal shape, built here because this is
    the first place anything outside a script or pytest actually
    serializes an Identity.
    """

    id: str
    email: str
    actor_type: ActorType
    status: str
    created_at: datetime

    @classmethod
    def from_identity(cls, identity: "Identity") -> "IdentityResponseSchema":
        """Build the response projection from a real Identity aggregate."""
        return cls(
            id=str(identity.id),
            email=str(identity.email),
            actor_type=identity.actor_type,
            status=identity.status.value,
            created_at=identity.created_at,
        )


class PendingIdentityResponseSchema(BaseModel):
    """HTTP response body representing one entry in Batch-25's Admin-only
    pending-identities queue (GET /identities/pending).

    Deliberately a *separate* schema from `IdentityResponseSchema`, not
    that schema plus an extra field: `IdentityResponseSchema` is the
    general-purpose Identity projection returned from register/authenticate/
    me/get-details, and Batch-23b's own "known gap" note is explicit that
    it stays role-less there on purpose (role isn't every caller's
    business). Here, role visibility is the *entire point* — an Admin
    reviewing a self-registered signup has nothing to approve or reject
    against without seeing what was claimed. `roles` is a list, matching
    the aggregate's real shape (`Identity.roles: frozenset[Role]`), even
    though exactly one role exists per identity today (self-registration
    only ever assigns the single requested role) — this doesn't
    presuppose that stays true once real Role management exists.
    """

    id: str
    email: str
    actor_type: ActorType
    status: str
    roles: list[str]
    created_at: datetime

    @classmethod
    def from_identity(cls, identity: "Identity") -> "PendingIdentityResponseSchema":
        """Build the response projection from a real Identity aggregate."""
        return cls(
            id=str(identity.id),
            email=str(identity.email),
            actor_type=identity.actor_type,
            status=identity.status.value,
            roles=sorted(role.name.value for role in identity.roles),
            created_at=identity.created_at,
        )


class TokenResponseSchema(BaseModel):
    """HTTP response body for POST /identities/authenticate — Batch-23.

    Replaces the plain `IdentityResponseSchema` that endpoint returned
    before: a successful login now needs to hand back something the
    client can use on every future request, not just describe who logged
    in. `token_type` is always "bearer" (lowercase, matching the
    `Authorization: Bearer <token>` header format) — included so the
    shape is self-describing, the same reason OAuth2 responses do it,
    even though this project doesn't implement OAuth2 itself.
    """

    access_token: str
    token_type: str = "bearer"
    identity: IdentityResponseSchema
