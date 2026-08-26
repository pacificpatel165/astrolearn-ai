"""Conversation HTTP endpoints — Batch 07 (ADR-013 point 7), extended by
Batch 11 ("Resume conversation") and Batch 12 ("Promote-to-Fact
workflow").

Access decided by analogy with `GET /facts` (routers/knowledge.py's own
docstring): asking a question is core learning functionality, not
curation, so any authenticated identity may call this — not Admin-only
the way `POST /facts`/`POST /documents` are. Batch 11 narrows this one
step further for both endpoints in this module: any authenticated
identity may *start* a conversation, but only that same learner may
resume it or read its history (`ConversationAccessDeniedError` -> 403).

Batch 12's `POST /messages/{message_id}/promote` is Admin-only
(curation, same access rule as `POST /facts`), and deliberately has
**no** per-learner ownership check the way resuming/reading a
Conversation does — Admin already has systemic curation authority over
Knowledge content elsewhere (any Document, any Fact), so this lets an
Admin promote any eligible message, not just one from a conversation
they personally started.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from apps.conversation.composition import (
    build_ask_question,
    build_get_conversation_history,
    build_promote_message_to_fact,
)
from apps.conversation.use_cases import (
    AskQuestionRequest,
    GetConversationHistoryRequest,
    PromoteMessageToFactRequest,
)
from domains.conversation.src.value_objects import ConversationId, MessageId
from domains.identity.src.aggregates import Identity

from ..dependencies import get_current_identity, get_db_session, require_admin
from ..schemas.conversation import (
    AskQuestionRequestSchema,
    AskQuestionResponseSchema,
    ConversationHistoryResponseSchema,
)
from ..schemas.knowledge import AddFactRequestSchema, FactResponseSchema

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


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=ConversationHistoryResponseSchema,
    status_code=status.HTTP_200_OK,
)
def get_conversation_history(
    conversation_id: str,
    identity: Identity = Depends(get_current_identity),
    session: Session = Depends(get_db_session),
) -> ConversationHistoryResponseSchema:
    """Return every Message belonging to one Conversation, oldest first
    (Batch 11, "Resume conversation") — the GUI's own answer to a
    reload previously starting a blank transcript (Batch 08's own
    docstring named this as a known, deferred gap).

    Restricted to the Conversation's own learner (AskUserQuestion,
    Batch 11): a 403 (`ConversationAccessDeniedError`) if the caller
    isn't who started it, same ownership rule `POST /conversations/ask`
    now enforces when resuming one.
    """
    use_case = build_get_conversation_history(session)

    result = use_case.execute(
        GetConversationHistoryRequest(
            conversation_id=ConversationId.from_string(conversation_id),
            learner_id=str(identity.id),
        )
    )

    return ConversationHistoryResponseSchema.from_result(result)


@router.post(
    "/messages/{message_id}/promote",
    response_model=FactResponseSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def promote_message_to_fact(
    message_id: str,
    request: AddFactRequestSchema,
    session: Session = Depends(get_db_session),
) -> FactResponseSchema:
    """Promote one assistant Message into a new, permanent Fact
    (Batch 12, ADR-011 point 5). Admin-only.

    Reuses `AddFactRequestSchema`/`FactResponseSchema` — the request
    and response shapes are identical to `POST /facts`, since this
    *is* adding a Fact, just with an extra eligibility check on an
    existing Message first. `request.content`/`request.topic` are the
    Admin's own (possibly edited) text, not read directly off the
    Message — see `PromoteMessageToFact`'s own docstring for why.

    201 Created, same as `POST /facts` — this does create the resource
    named by a real `Location`-shaped response (a new Fact), unlike
    the 200s elsewhere in this module for synchronous but
    non-resource-creating calls.
    """
    use_case = build_promote_message_to_fact(session)

    result = use_case.execute(
        PromoteMessageToFactRequest(
            message_id=MessageId.from_string(message_id),
            content=request.content,
            topic=request.topic,
        )
    )

    return FactResponseSchema.from_fact(result.fact)
