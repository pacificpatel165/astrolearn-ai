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
    """HTTP request body for POST /identities.

    `display_name` (Session 3, Batch 16) is required, matching the
    "Required at registration" design decision — `min_length=1` rejects
    an empty string at the schema boundary with a 422 before the request
    even reaches `RegisterIdentity`, which re-validates it for real via
    `DisplayName.from_string()` (whitespace-only strings, for instance,
    pass Pydantic's `min_length` check but not that one).
    """

    email: EmailStr
    password: str = Field(min_length=1)
    actor_type: ActorType = ActorType.USER
    display_name: str = Field(min_length=1, max_length=100)
    requested_role: SelfServeRole = SelfServeRole.STUDENT


class ChangeDisplayNameRequestSchema(BaseModel):
    """HTTP request body for both change-display-name endpoints
    (POST /identities/me/change-display-name and
    POST /identities/{identity_id}/change-display-name) — Session 3,
    Batch 16. One shared schema, same reasoning as
    `RoleActionRequestSchema`: both endpoints take the same input shape,
    only the target identity (self vs. path id) and the authorization
    gate differ.
    """

    display_name: str = Field(min_length=1, max_length=100)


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


class RoleActionRequestSchema(BaseModel):
    """HTTP request body for POST /identities/{identity_id}/assign-role and
    POST /identities/{identity_id}/revoke-role — Batch-39b.

    One shared schema for both endpoints: both take exactly the same
    input shape (which role, by name), the only difference is which use
    case the router hands it to. `role_name` is plain `str`, not a closed
    enum like `SelfServeRole` — unlike self-registration, an Admin
    assigning/revoking roles isn't limited to a safe subset; any role
    that exists in the catalog is fair game (enforced by `RoleRepository
    .find_by_name` returning None -> 404, not by narrowing what this
    schema accepts).
    """

    role_name: str = Field(min_length=1)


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

    A deliberately thin projection (id, email, actor_type, status, roles,
    created_at) — not the full aggregate. UC-011's own docstring already
    flags that a real "Identity Summary" read-model is still owed; this
    is that projection's first, minimal shape, built here because this is
    the first place anything outside a script or pytest actually
    serializes an Identity.

    Batch-33b: `roles` added. Originally left out on purpose ("role isn't
    every caller's business" — see PendingIdentityResponseSchema's own
    docstring for the fuller history) — this schema is also what GET /me
    returns, though, and the SvelteKit GUI's /me page hit a real,
    concrete need for it: it links to the Admin-only /pending page for
    every logged-in caller, because the client had no way to know whether
    the caller was an Admin and so couldn't decide when to hide that
    link. The 403 /pending itself already returns for non-admins meant
    nothing was ever actually exposed, but showing a link that only ever
    dead-ends for most users is still bad UX. The distinction that keeps
    this consistent with the original reasoning: this is always the
    caller's *own* roles (from GET /me, resolved from their own bearer
    token), never someone else's — nothing here lets a caller see another
    identity's roles, which is still exactly what `require_admin` on
    GET /pending and GET /{identity_id} continues to gate.
    """

    id: str
    email: str
    actor_type: ActorType
    status: str
    roles: list[str]
    created_at: datetime
    display_name: str

    @classmethod
    def from_identity(cls, identity: Identity) -> IdentityResponseSchema:
        """Build the response projection from a real Identity aggregate."""
        return cls(
            id=str(identity.id),
            email=str(identity.email),
            actor_type=identity.actor_type,
            status=identity.status.value,
            roles=sorted(role.name.value for role in identity.roles),
            created_at=identity.created_at,
            display_name=str(identity.display_name),
        )


class PendingIdentityResponseSchema(BaseModel):
    """HTTP response body representing one entry in Batch-25's Admin-only
    pending-identities queue (GET /identities/pending).

    Deliberately a *separate* schema from `IdentityResponseSchema`, not
    that schema plus an extra field — even though both now carry `roles`
    (Batch-33b added it to `IdentityResponseSchema` too, see that
    schema's own docstring). The distinction that still matters: this
    schema exposes *someone else's* roles to an Admin reviewing a signup,
    gated by `require_admin`; `IdentityResponseSchema` only ever exposes
    a caller's *own* roles, via GET /me, resolved from their own bearer
    token. Same field, different authorization story — worth keeping as
    two schemas so that story stays explicit at each call site rather
    than implied by which fields happen to be populated. `roles` is a list, matching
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
    display_name: str

    @classmethod
    def from_identity(cls, identity: Identity) -> PendingIdentityResponseSchema:
        """Build the response projection from a real Identity aggregate."""
        return cls(
            id=str(identity.id),
            email=str(identity.email),
            actor_type=identity.actor_type,
            status=identity.status.value,
            roles=sorted(role.name.value for role in identity.roles),
            created_at=identity.created_at,
            display_name=str(identity.display_name),
        )


class AdminIdentityResponseSchema(BaseModel):
    """HTTP response body representing one entry in Batch-38c's Admin-only
    "every identity" view (GET /identities).

    A third schema, field-identical to `IdentityResponseSchema` and
    `PendingIdentityResponseSchema` today, kept separate for the same
    reason those two are kept separate from each other (see
    `PendingIdentityResponseSchema`'s own docstring): each represents a
    distinct authorization story, even when the fields happen to match.
    This one is the broadest of the three — *any* identity's roles,
    regardless of status, visible only to an Admin (`require_admin`) —
    which is exactly the gap Batch-37's real-world testing found: there
    was no way to find a DEACTIVATED identity's id short of a direct
    `psql` query. This is what the admin dashboard (Batch-38d) will list
    from, with GET /identities/pending remaining the narrower,
    approval-queue-specific view it already was.
    """

    id: str
    email: str
    actor_type: ActorType
    status: str
    roles: list[str]
    created_at: datetime
    display_name: str

    @classmethod
    def from_identity(cls, identity: Identity) -> AdminIdentityResponseSchema:
        """Build the response projection from a real Identity aggregate."""
        return cls(
            id=str(identity.id),
            email=str(identity.email),
            actor_type=identity.actor_type,
            status=identity.status.value,
            roles=sorted(role.name.value for role in identity.roles),
            created_at=identity.created_at,
            display_name=str(identity.display_name),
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
