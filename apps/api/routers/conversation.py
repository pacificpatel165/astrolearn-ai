"""Conversation HTTP endpoints — Batch 07 (ADR-013 point 7).

Access decided by analogy with `GET /facts` (routers/knowledge.py's own
docstring): asking a question is core learning functionality, not
curation, so any authenticated identity may call this — not Admin-only
the way `POST /facts`/`POST /documents` are.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from apps.conversation.composition import build_ask_question
from apps.conversation.use_cases import AskQuestionRequest
from domains.conversation.src.value_objects import ConversationId
from domains.identity.src.aggregates import Identity

from ..dependencies import get_current_identity, get_db_session
from ..schemas.conversation import AskQuestionRequestSchema, AskQuestionResponseSchema

router = APIRouter(tags=["conversations"])


@router.post(
    "/conversations/ask",
    response_model=AskQuestionResponseSchema,
    status_code=status.HTTP_200_OK,
)
def ask_question(
    request: AskQuestionRequestSchema,
    identity: Identity = Depends(get_current_identity),
    session: Session = Depends(get_db_session),
) -> AskQuestionResponseSchema:
    """Ask a question, grounded in ingested content when a confident
    match exists, or answered from general knowledge otherwise
    (ADR-013 point 7). Any authenticated identity.

    200, not 201/202 — this isn't creating a resource named by the
    response URI, it's a synchronous request/response exchange (unlike
    `POST /documents`'s async pipeline), same status family
    `POST /facts/bulk`'s own summary-report response uses.
    """
    use_case = build_ask_question(session)

    conversation_id = (
        ConversationId.from_string(request.conversation_id)
        if request.conversation_id is not None
        else None
    )

    result = use_case.execute(
        AskQuestionRequest(
            question=request.question,
            learner_id=str(identity.id),
            conversation_id=conversation_id,
        )
    )

    return AskQuestionResponseSchema.from_result(result)
