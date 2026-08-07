"""Identity HTTP endpoints.

Batch-16 wired POST /identities (Register Identity, UC-001). Batch-17
adds POST /identities/authenticate (Authenticate Identity, UC-003). The
remaining six use cases already built in apps/identity/ (Activate,
Change Password, Lock, Unlock, Get Identity Details, Deactivate) each
get their own endpoint in a later batch — one at a time, same as every
other batch this project has done, rather than wiring all eight at once.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from apps.identity.composition import (
    build_authenticate_identity,
    build_register_identity,
)
from apps.identity.use_cases import AuthenticateIdentityRequest, RegisterIdentityRequest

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
