"""Identity HTTP endpoints.

Batch-16 wired POST /identities (Register Identity, UC-001). Batch-17
added POST /identities/authenticate (Authenticate Identity, UC-003).
Batch-19 added POST /identities/{identity_id}/activate (Activate
Identity, UC-009). Batch-20 added deactivate, lock, unlock. Batch-21
added GET /identities/{identity_id} (Get Identity Details, UC-011).
Batch-22 added POST /identities/{identity_id}/change-password (UC-004) —
the last of the eight use cases built in apps/identity/ to get an
endpoint. Batch-23 adds session/auth: authenticate now returns a bearer
token instead of just identity details, and GET /identities/me is the
first endpoint that requires one, resolving the caller from their token
via `get_current_identity` rather than trusting a path parameter.
Batch-24 adds authorization: activate/deactivate/lock/unlock and
GET /{identity_id} now all require `require_admin` — closing the gap
Batch-21 flagged (any caller could fetch any identity's details) and
making the other four genuinely admin-only instead of open to anyone who
knew an id. Register, authenticate, and GET /me stay open — those are
exactly the self-service actions that must work before/without an Admin.
change-password is deliberately left open too, for now: it already
requires knowing the current password, which is its own form of proof;
tightening it to "caller must be self-or-admin" is a real future
improvement, not silently done here.

Batch-25 adds GET /identities/pending (List Pending Identities) —
Admin-only, and the first endpoint whose whole purpose is exposing
role — *someone else's*, gated by require_admin. Batch-33b later added
`roles` to IdentityResponseSchema too (so GET /me can expose a caller's
own roles, letting the GUI decide what to show them), but that's a
different authorization story than this endpoint's: see
IdentityResponseSchema's and PendingIdentityResponseSchema's own
docstrings for how those two stay distinct despite sharing a field name.

Batch-37 adds DELETE /identities/{identity_id} — Admin-only, permanently
removes an Identity. Not a numbered use case in the original catalogue;
built in response to a real gap Batch-35's reject action surfaced (a
rejected identity permanently occupies its email with no way back — see
MASTER_PROGRESS.md's Batch-37 entry for the full state-machine
reasoning). Guarded to PENDING_VERIFICATION/DEACTIVATED identities only
by DeleteIdentity itself; ACTIVE/LOCKED identities must be deactivated
first, which raises InvalidIdentityStateError (409) — irreversible
operations get an extra, honest step, not a shortcut.

Batch-38c adds GET /identities (List All Identities) — Admin-only, the
"every identity, any status" counterpart to Batch-25's pending-only
queue. Built for the same real gap Batch-37's manual testing surfaced:
there was no way through the app itself to find, say, a DEACTIVATED
identity's id (Prashant had to fall back to a direct `psql` query) —
this is the read side the upcoming admin dashboard (Batch-38d) lists
from, so a reactivate/delete action has something to target without
that workaround. Shares its HTTP path with POST /identities
(registration) — different method, no route ordering conflict, since
FastAPI dispatches on method before path pattern.

Batch-39b adds POST /identities/{identity_id}/assign-role and
POST /identities/{identity_id}/revoke-role (UC-006/UC-007) — Admin-only,
same rationale as activate/deactivate/lock/unlock. The use cases these
call have been blocked since Batch-07/09 on a real RoleRepository, which
Batch-39a just built. Batch-39c then retrofitted RegisterIdentity to
look up (and seed, on first use) the same shared Role catalog by name,
so a self-registered identity's role is the exact same catalog row these
two endpoints resolve — see AssignRole's/RevokeRole's own docstrings for
the short window that wasn't true before Batch-39c.

Route ordering note: GET /identities/me and GET /identities/pending are
both registered before GET /identities/{identity_id} on purpose.
FastAPI/Starlette compiles a `UUID`-typed path param into a regex that
neither "me" nor "pending" would match anyway, so this likely isn't
load-bearing — but putting static paths first is the conventional,
don't-rely-on-converter-internals way to avoid any ambiguity between a
literal segment and a dynamic one.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from apps.identity.composition import (
    build_activate_identity,
    build_assign_role,
    build_authenticate_identity,
    build_change_display_name,
    build_change_password,
    build_deactivate_identity,
    build_delete_identity,
    build_get_identity_details,
    build_list_all_identities,
    build_list_pending_identities,
    build_lock_identity,
    build_register_identity,
    build_revoke_role,
    build_unlock_identity,
)
from apps.identity.use_cases import (
    ActivateIdentityRequest,
    AssignRoleRequest,
    AuthenticateIdentityRequest,
    ChangeDisplayNameRequest,
    ChangePasswordRequest,
    DeactivateIdentityRequest,
    DeleteIdentityRequest,
    GetIdentityDetailsRequest,
    LockIdentityRequest,
    RegisterIdentityRequest,
    RevokeRoleRequest,
    UnlockIdentityRequest,
)
from domains.identity.src.aggregates import Identity

from ..dependencies import (
    get_current_identity,
    get_db_session,
    get_token_service,
    require_admin,
)
from ..schemas.identity import (
    AdminIdentityResponseSchema,
    AuthenticateIdentityRequestSchema,
    ChangeDisplayNameRequestSchema,
    ChangePasswordRequestSchema,
    IdentityResponseSchema,
    LockIdentityRequestSchema,
    PendingIdentityResponseSchema,
    RegisterIdentityRequestSchema,
    RoleActionRequestSchema,
    TokenResponseSchema,
)

router = APIRouter(prefix="/identities", tags=["identities"])


@router.post(
    "",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
def register_identity(
    body: RegisterIdentityRequestSchema,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Register a new Identity (UC-001).

    Thin by design: parse -> build the real use case from the composition
    root -> execute -> project the result. No business logic lives here;
    EmailAlreadyRegisteredError, InvalidPasswordPolicyError, and
    RoleNotEligibleForSelfRegistrationError (raised deeper in
    RegisterIdentity — the latter defense-in-depth, since
    `body.requested_role`'s `SelfServeRole` type already keeps "Admin"
    out at the schema level) are translated to HTTP responses by the
    app-wide handler in errors.py, not caught here.
    """
    use_case = build_register_identity(session)

    result = use_case.execute(
        RegisterIdentityRequest(
            email=body.email,
            password=body.password,
            actor_type=body.actor_type,
            display_name=body.display_name,
            requested_role=body.requested_role,
        )
    )

    return IdentityResponseSchema.from_identity(result.identity)


@router.post(
    "/{identity_id}/activate",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def activate_identity(
    identity_id: UUID,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Activate an Identity by id (UC-009).

    Batch-24: Admin-only. This is the endpoint the admin-approval model
    (agreed on instead of email verification, since this project has no
    SMTP infra) actually depends on — an Admin reviewing a self-registered
    identity and deciding to activate it.

    No request body — the id in the path is the only input, same as the
    use case itself. Typed as `UUID`, not `str`: FastAPI/Pydantic then
    rejects a malformed id (e.g. "/identities/not-a-uuid/activate") with
    a 422 automatically, before the use case ever runs. Without this,
    a bad id would reach `IdentityId.from_string()` and raise
    `InvalidIdentityIdError` — a plain `ValueError`, not an
    `IdentityDomainError` — which the app-wide handler in errors.py
    doesn't cover, so it would surface as an unhandled 500 instead of a
    422. IdentityNotFoundError (well-formed id, unknown identity) and
    InvalidIdentityStateError (e.g. a Locked identity, which
    Identity.activate() refuses outright) are both translated to HTTP
    responses by that handler.
    """
    use_case = build_activate_identity(session)

    result = use_case.execute(ActivateIdentityRequest(identity_id=str(identity_id)))

    return IdentityResponseSchema.from_identity(result.identity)


@router.post(
    "/authenticate",
    response_model=TokenResponseSchema,
    status_code=status.HTTP_200_OK,
)
def authenticate_identity(
    body: AuthenticateIdentityRequestSchema,
    session: Session = Depends(get_db_session),
) -> TokenResponseSchema:
    """Authenticate an Identity by email and password (UC-003).

    Batch-23: now issues a bearer token on success instead of just
    returning identity details — the token is what every future
    protected endpoint (starting with GET /identities/me) actually
    checks. Token issuance happens here, in the API layer, after
    AuthenticateIdentity has already done all the real work; the use
    case itself is untouched and still knows nothing about tokens or
    HTTP (see JwtTokenService's own docstring for why that split exists).
    InvalidCredentialsError (bad email or password, collapsed into one
    message deliberately — see the exception's own docstring) and
    InvalidIdentityStateError (identity exists and credentials match,
    but isn't Active) are both translated to HTTP responses by the
    app-wide handler in errors.py, same as before.
    """
    use_case = build_authenticate_identity(session)

    result = use_case.execute(
        AuthenticateIdentityRequest(email=body.email, password=body.password)
    )

    token_service = get_token_service()
    access_token = token_service.issue_token(str(result.identity.id))

    return TokenResponseSchema(
        access_token=access_token,
        identity=IdentityResponseSchema.from_identity(result.identity),
    )


@router.get(
    "/me",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
)
def get_my_identity(
    current_identity: Identity = Depends(get_current_identity),
) -> IdentityResponseSchema:
    """Return the caller's own Identity, resolved from their bearer token.

    The first protected endpoint: no id in the path or body at all — who
    you are comes entirely from `Authorization: Bearer <token>`, verified
    by `get_current_identity`. A missing, malformed, expired, or
    otherwise invalid token means this dependency itself raises a 401
    before this function body ever runs; there's nothing left for the
    endpoint to check.
    """
    return IdentityResponseSchema.from_identity(current_identity)


@router.post(
    "/me/change-display-name",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
)
def change_my_display_name(
    body: ChangeDisplayNameRequestSchema,
    current_identity: Identity = Depends(get_current_identity),
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Change the caller's own display name (Session 3, Batch 16).

    Same self-resolution pattern as GET /me: no id in the path or body,
    who's being changed comes entirely from the caller's own bearer
    token via `get_current_identity`. Registered before
    POST /identities/{identity_id}/change-display-name (below) for the
    same static-before-dynamic reason GET /me precedes
    GET /{identity_id} — "me" would never match the `UUID`-typed path
    param anyway, but this keeps route ordering unambiguous by
    convention.
    """
    use_case = build_change_display_name(session)

    result = use_case.execute(
        ChangeDisplayNameRequest(
            identity_id=str(current_identity.id),
            display_name=body.display_name,
        )
    )

    return IdentityResponseSchema.from_identity(result.identity)


@router.get(
    "/pending",
    response_model=list[PendingIdentityResponseSchema],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def list_pending_identities(
    session: Session = Depends(get_db_session),
) -> list[PendingIdentityResponseSchema]:
    """List every Identity currently awaiting Admin approval (Batch-25).

    Admin-only, same as activate/deactivate/lock/unlock/get-details. No
    request body or query params — the filter (PENDING_VERIFICATION) is
    the use case's own fixed concern, not something a caller varies.
    Ordered oldest-first by `find_by_status` (see
    SqlAlchemyIdentityRepository's own docstring), so whoever has been
    waiting longest for review appears first.

    Uses `PendingIdentityResponseSchema`, not `IdentityResponseSchema` —
    this is the one place `roles` is actually exposed over HTTP, since an
    Admin reviewing a signup needs to see what role was claimed
    (Student/Parent/Teacher, Batch-23b) to have anything to approve or
    reject against.
    """
    use_case = build_list_pending_identities(session)

    result = use_case.execute()

    return [
        PendingIdentityResponseSchema.from_identity(identity)
        for identity in result.identities
    ]


@router.get(
    "",
    response_model=list[AdminIdentityResponseSchema],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def list_all_identities(
    session: Session = Depends(get_db_session),
) -> list[AdminIdentityResponseSchema]:
    """List every Identity, regardless of status (Batch-38c).

    Admin-only, same as list_pending_identities above — but unfiltered,
    where that one is fixed to PENDING_VERIFICATION. This is the read
    side the admin dashboard (Batch-38d) lists from: an Admin needs to
    find a DEACTIVATED identity to reactivate, or any identity at all to
    review, not just ones still awaiting first approval. Same GET method
    on the same `/identities` path POST already uses for registration —
    no conflict, FastAPI dispatches on HTTP method first. Ordered
    oldest-first by `find_all` (see SqlAlchemyIdentityRepository's own
    docstring), same convention as list_pending_identities.

    Uses `AdminIdentityResponseSchema`, a third schema alongside
    `IdentityResponseSchema` and `PendingIdentityResponseSchema` — see
    that new schema's own docstring for why a third, field-identical
    schema is still the right call here rather than reusing either.
    """
    use_case = build_list_all_identities(session)

    result = use_case.execute()

    return [
        AdminIdentityResponseSchema.from_identity(identity)
        for identity in result.identities
    ]


@router.post(
    "/{identity_id}/deactivate",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def deactivate_identity(
    identity_id: UUID,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Deactivate an Identity by id (UC-010).

    Batch-24: Admin-only, same rationale as activate_identity above.

    Same shape as activate_identity above, including the `UUID` path
    param typing for the same reason (a clean 422 on a malformed id,
    not an unhandled 500). Unlike activate, `Identity.deactivate()` has
    no "must currently be X" precondition — it works from any status —
    so the only failure mode here is IdentityNotFoundError (404).
    """
    use_case = build_deactivate_identity(session)

    result = use_case.execute(DeactivateIdentityRequest(identity_id=str(identity_id)))

    return IdentityResponseSchema.from_identity(result.identity)


@router.post(
    "/{identity_id}/lock",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def lock_identity(
    identity_id: UUID,
    body: LockIdentityRequestSchema,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Lock an Identity by id (UC-008).

    Batch-24: Admin-only, same rationale as activate_identity above.

    `locked_at` is never accepted from the request — LockIdentity sets
    it itself to "now", the same rule the use case already enforces.
    IdentityNotFoundError (404) and InvalidIdentityStateError (409 — only
    Active identities can be locked) are translated by the app-wide
    handler; a malformed `reason` is rejected by the schema itself (422)
    before this function body even runs.
    """
    use_case = build_lock_identity(session)

    result = use_case.execute(
        LockIdentityRequest(
            identity_id=str(identity_id),
            reason=body.reason,
            locked_by=body.locked_by,
        )
    )

    return IdentityResponseSchema.from_identity(result.identity)


@router.post(
    "/{identity_id}/assign-role",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def assign_role(
    identity_id: UUID,
    body: RoleActionRequestSchema,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Assign a Role to an Identity by name (UC-006, Batch-39b).

    Admin-only, same rationale as activate_identity above. `role_name`
    must already exist in the Role catalog Batch-39a built —
    RoleNotFoundError (404) if it doesn't, IdentityNotFoundError (404)
    if the identity id doesn't exist. Assigning a role the identity
    already holds is a silent no-op (see AssignRole's own docstring for
    the known limitation around self-registered identities' roles not
    yet matching this catalog by id — resolves once Batch-39c ships).
    """
    use_case = build_assign_role(session)

    result = use_case.execute(
        AssignRoleRequest(identity_id=str(identity_id), role_name=body.role_name)
    )

    return IdentityResponseSchema.from_identity(result.identity)


@router.post(
    "/{identity_id}/revoke-role",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def revoke_role(
    identity_id: UUID,
    body: RoleActionRequestSchema,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Revoke a Role from an Identity by name (UC-007, Batch-39b).

    Admin-only, same rationale as activate_identity above.
    RoleNotFoundError (404), IdentityNotFoundError (404), and — new as
    of this batch — IdentityMustHaveAtLeastOneRoleError (409, an
    Identity can never be left with zero roles) are all translated by
    the app-wide handler. Revoking a role the identity doesn't currently
    hold is a silent no-op, same idempotent stance assign-role takes.
    """
    use_case = build_revoke_role(session)

    result = use_case.execute(
        RevokeRoleRequest(identity_id=str(identity_id), role_name=body.role_name)
    )

    return IdentityResponseSchema.from_identity(result.identity)


@router.post(
    "/{identity_id}/unlock",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def unlock_identity(
    identity_id: UUID,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Unlock an Identity by id — companion to UC-008, not its own
    numbered use case (see UnlockIdentity's own docstring for why).

    Batch-24: Admin-only, same rationale as activate_identity above.

    No-ops unless the identity is currently Locked; only real failure
    mode here is IdentityNotFoundError (404).
    """
    use_case = build_unlock_identity(session)

    result = use_case.execute(UnlockIdentityRequest(identity_id=str(identity_id)))

    return IdentityResponseSchema.from_identity(result.identity)


@router.delete(
    "/{identity_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
def delete_identity(
    identity_id: UUID,
    session: Session = Depends(get_db_session),
) -> None:
    """Permanently delete an Identity by id (Batch-37).

    Admin-only, same rationale as activate_identity above. No response
    body on success — 204, matching the use case's own `None` return;
    there's no aggregate left to project once this succeeds.

    IdentityNotFoundError (404) and InvalidIdentityStateError (409 — only
    PENDING_VERIFICATION or DEACTIVATED identities can be deleted; an
    Active or Locked identity must be deactivated first) are both
    translated to HTTP responses by the app-wide handler in errors.py.
    """
    use_case = build_delete_identity(session)

    use_case.execute(DeleteIdentityRequest(identity_id=str(identity_id)))


@router.get(
    "/{identity_id}",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def get_identity_details(
    identity_id: UUID,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Get an Identity's details by id (UC-011).

    The only GET so far — read-only, no domain service, nothing mutated.
    IdentityNotFoundError (404) is translated by the app-wide handler.

    **Batch-24 closes the gap this docstring used to flag:** UC-011's own
    docstring notes its second business rule — "caller must be
    authorized" — and until now there was no way to enforce it, since
    there was no authenticated-caller/session concept anywhere in this
    codebase. Before Batch-23/24, *any* caller who knew or guessed a
    valid identity id could fetch that identity's details. Now gated by
    `require_admin`: only an Admin caller can look up another identity's
    details by id. (A caller looking up their *own* details should use
    GET /identities/me instead, which requires no special role.)
    """
    use_case = build_get_identity_details(session)

    result = use_case.execute(GetIdentityDetailsRequest(identity_id=str(identity_id)))

    return IdentityResponseSchema.from_identity(result.identity)


@router.post(
    "/{identity_id}/change-password",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
)
def change_password(
    identity_id: UUID,
    body: ChangePasswordRequestSchema,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Change an Identity's password (UC-004).

    The most exception paths of any endpoint so far, all already mapped
    by the app-wide handler in errors.py: IdentityNotFoundError (404),
    CurrentPasswordIncorrectError (401 — wrong current password, same
    status family as a failed login, for the same reason: it's a
    rejected credential), InvalidPasswordPolicyError (422 — new password
    too short) and NewPasswordMustDifferFromCurrentError (422 — new
    password same as current, checked by re-verifying the new plaintext
    against the old hash, since bcrypt salts every hash so hash equality
    never works — see PasswordChangeService's own docstring).
    """
    use_case = build_change_password(session)

    result = use_case.execute(
        ChangePasswordRequest(
            identity_id=str(identity_id),
            current_password=body.current_password,
            new_password=body.new_password,
        )
    )

    return IdentityResponseSchema.from_identity(result.identity)


@router.post(
    "/{identity_id}/change-display-name",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def change_identity_display_name(
    identity_id: UUID,
    body: ChangeDisplayNameRequestSchema,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Change any Identity's display name by id (Session 3, Batch 16).

    Admin-only counterpart to POST /identities/me/change-display-name
    above — same `ChangeDisplayName` use case, same
    `ChangeDisplayNameRequestSchema` body, the only difference is where
    the target identity_id comes from (the path, not the caller's own
    token) and that `require_admin` gates it. This is a stricter access
    model than change-password's (deliberately left open to any caller
    who knows the current password, see this module's own docstring) —
    there's no equivalent "proof of ownership" a display-name change can
    require, so an Admin doing it on someone else's behalf is gated
    instead of left open.
    """
    use_case = build_change_display_name(session)

    result = use_case.execute(
        ChangeDisplayNameRequest(
            identity_id=str(identity_id),
            display_name=body.display_name,
        )
    )

    return IdentityResponseSchema.from_identity(result.identity)
