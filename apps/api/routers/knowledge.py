"""Knowledge (Fact) HTTP endpoints — Batch-03.

Access decided explicitly at batch start (Prashant): POST is Admin-only
(adding a Fact is curation, same authorization story as Role
management), GET is open to any authenticated identity (Facts are
learning content — Student/Parent/Teacher/Admin should all be able to
read them). Neither endpoint is fully public — no endpoint in this
project is unauthenticated except register/authenticate/health.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from apps.knowledge.composition import build_add_fact, build_list_facts
from apps.knowledge.use_cases import AddFactRequest

from ..dependencies import get_current_identity, get_db_session, require_admin
from ..schemas.knowledge import AddFactRequestSchema, FactResponseSchema

router = APIRouter(prefix="/facts", tags=["facts"])


@router.post(
    "",
    response_model=FactResponseSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def add_fact(
    request: AddFactRequestSchema,
    session: Session = Depends(get_db_session),
) -> FactResponseSchema:
    """Add a new Fact to the knowledge base. Admin-only."""
    use_case = build_add_fact(session)

    result = use_case.execute(
        AddFactRequest(content=request.content, topic=request.topic)
    )

    return FactResponseSchema.from_fact(result.fact)


@router.get(
    "",
    response_model=list[FactResponseSchema],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_identity)],
)
def list_facts(
    session: Session = Depends(get_db_session),
) -> list[FactResponseSchema]:
    """List every Fact in the knowledge base. Any authenticated identity.

    No topic filtering yet — that's Batch-04's job
    ("topic-aware querying"); this returns everything, same "just give
    me everything" shape ListAllIdentities/ListRoles already established
    for their own first cut.
    """
    use_case = build_list_facts(session)

    result = use_case.execute()

    return [FactResponseSchema.from_fact(fact) for fact in result.facts]
