"""Role HTTP endpoints — Batch-39d.

Just one endpoint so far: GET /roles, Admin-only, listing the catalog
Batch-39a built and Batch-39c started actually populating. This is what
the admin GUI's assign-role control needs to offer real choices instead
of requiring an Admin to already know an exact role name to type. No
"create role" endpoint yet — the catalog is still populated exclusively
as a side effect of self-registration's find-or-create (RegisterIdentity,
Batch-39c); a dedicated create/rename/delete surface for roles is real
future work, not modeled speculatively ahead of a use case that needs it.

Separate router/prefix from identity.py's `/identities` — Role is a
distinct resource in its own right (the catalog, not any one identity's
relationship to it), even though it lives in the same Identity domain.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from apps.identity.composition import build_list_roles

from ..dependencies import get_db_session, require_admin
from ..schemas.role import RoleResponseSchema

router = APIRouter(prefix="/roles", tags=["roles"])


@router.get(
    "",
    response_model=list[RoleResponseSchema],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def list_roles(
    session: Session = Depends(get_db_session),
) -> list[RoleResponseSchema]:
    """List every Role in the catalog (Batch-39d).

    Admin-only, same rationale as every other admin-facing endpoint in
    this codebase. No request body or query params — same "just give me
    everything" shape ListAllIdentities already established.
    """
    use_case = build_list_roles(session)

    result = use_case.execute()

    return [RoleResponseSchema.from_role(role) for role in result.roles]
