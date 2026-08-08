"""Identity HTTP endpoints.

Batch-16 wired POST /identities (Register Identity, UC-001). Batch-17
added POST /identities/authenticate (Authenticate Identity, UC-003).
Batch-19 adds POST /identities/{identity_id}/activate (Activate Identity,
UC-009). The remaining five use cases already built in apps/identity/
(Change Password, Lock, Unlock, Get Identity Details, Deactivate) each
get their own endpoint in a later batch — one at a time, same as every
other batch this project has done, rather than wiring all eight at once.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from apps.identity.composition import (
    build_activate_identity,
    build_authenticate_identity,
    build_register_identity,
)
from apps.identity.use_cases import (
    ActivateIdentityRequest,
    AuthenticateIdentityRequest,
    RegisterIdentityRequest,
)

from ..dependencies import get_db_session
from ..schemas.identity import (
    AuthenticateIdentityRequestSchema,
    IdentityResponseSchema,
    RegisterIdentityRequestSchema,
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
    EmailAlreadyRegisteredError and InvalidPasswordPolicyError (raised
    deeper in RegisterIdentity) are translated to HTTP responses by the
    app-wide handler in errors.py, not caught here.
    """
    use_case = build_register_identity(session)

    result = use_case.execute(
        RegisterIdentityRequest(
            email=body.email,
            password=body.password,
            actor_type=body.actor_type,
        )
    )

    return IdentityResponseSchema.from_identity(result.identity)


@router.post(
    "/{identity_id}/activate",
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
)
def activate_identity(
    identity_id: UUID,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Activate an Identity by id (UC-009).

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
    response_model=IdentityResponseSchema,
    status_code=status.HTTP_200_OK,
)
def authenticate_identity(
    body: AuthenticateIdentityRequestSchema,
    session: Session = Depends(get_db_session),
) -> IdentityResponseSchema:
    """Authenticate an Identity by email and password (UC-003).

    Same thin shape as register_identity above. No session/token concept
    exists yet (that's future work, not faked here) — a successful call
    just returns the authenticated Identity's projection, same response
    shape as registration. InvalidCredentialsError (bad email or
    password, collapsed into one message deliberately — see the
    exception's own docstring) and InvalidIdentityStateError (identity
    exists and credentials match, but isn't Active) are both translated
    to HTTP responses by the app-wide handler in errors.py.
    """
    use_case = build_authenticate_identity(session)

    result = use_case.execute(
        AuthenticateIdentityRequest(email=body.email, password=body.password)
    )

    return IdentityResponseSchema.from_identity(result.identity)
