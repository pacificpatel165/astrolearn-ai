"""Identity HTTP endpoints.

Batch-16 wires exactly one: POST /identities (Register Identity, UC-001).
The other seven use cases already built in apps/identity/ (Authenticate,
Activate, Change Password, Lock, Unlock, Get Identity Details,
Deactivate) each get their own endpoint in a later batch — one at a time,
same as every other batch this project has done, rather than wiring all
eight at once.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from apps.identity.composition import build_register_identity
from apps.identity.use_cases import RegisterIdentityRequest

from ..dependencies import get_db_session
from ..schemas.identity import IdentityResponseSchema, RegisterIdentityRequestSchema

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
