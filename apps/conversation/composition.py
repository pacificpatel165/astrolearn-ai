"""Composition Root for apps/conversation — wires real adapters
together.

Same "the one place allowed to reach across domain boundaries" role
`apps/assessment/composition.py` plays, extended one step further:
this wires together *two other domains'* composition roots at once —
`apps.ai_intelligence.composition.build_embedding_client()`/
`build_vector_store()`/`build_llm_client()`, and Knowledge's own
`SqlAlchemyFactRepository`/`SqlAlchemyChunkRepository` directly (no
`apps.knowledge.composition` builder exists for a bare repository —
`build_add_fact`/etc. all return fully wired use cases, not the
repository alone, so this constructs them the same way
`apps/knowledge/composition.py` itself does).
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from apps.ai_intelligence.composition import (
    build_embedding_client,
    build_llm_client,
    build_vector_store,
)
from apps.knowledge.composition import build_add_fact
from infrastructure.config import get_settings
from infrastructure.persistence import (
    SqlAlchemyChunkRepository,
    SqlAlchemyConversationRepository,
    SqlAlchemyFactRepository,
    SqlAlchemyMessageRepository,
)

from .use_cases import AskQuestion, GetConversationHistory, PromoteMessageToFact


def build_ask_question(session: Session) -> AskQuestion:
    """Wire a fully real AskQuestion use case for one unit of work.

    Batch 07 (ADR-013 point 7). A `Session` is passed in rather than
    created here — same one-Session-per-call contract every `build_*`
    function taking a session in this codebase follows. Only the
    Conversation/Message/Fact/Chunk repositories need that session; the
    embedding, vector-search, and LLM calls have no database
    unit-of-work to participate in (see `apps/ai_intelligence/
    composition.py`'s own docstring).
    """
    return AskQuestion(
        conversation_repository=SqlAlchemyConversationRepository(session),
        message_repository=SqlAlchemyMessageRepository(session),
        fact_repository=SqlAlchemyFactRepository(session),
        chunk_repository=SqlAlchemyChunkRepository(session),
        embedding_client=build_embedding_client(),
        vector_store=build_vector_store(),
        llm_client=build_llm_client(),
        confidence_threshold=get_settings().conversation.confidence_threshold,
    )


def build_get_conversation_history(session: Session) -> GetConversationHistory:
    """Wire a fully real GetConversationHistory use case for one unit of
    work.

    Batch 11 ("Resume conversation"). Only needs the two Conversation-
    domain repositories — no embedding/vector-search/LLM ports, unlike
    `build_ask_question`, since this is a plain read with no answer to
    generate.
    """
    return GetConversationHistory(
        conversation_repository=SqlAlchemyConversationRepository(session),
        message_repository=SqlAlchemyMessageRepository(session),
    )


def build_promote_message_to_fact(session: Session) -> PromoteMessageToFact:
    """Wire a fully real PromoteMessageToFact use case for one unit of
    work.

    Batch 12 (ADR-011 point 5). Reuses Knowledge's own
    `build_add_fact` rather than reconstructing a `FactRepository`/
    `FactIndexingQueue` pair here a second time — this is the same
    "reach into another domain's own composition root instead of
    duplicating its wiring" pattern `apps/assessment/composition.py`
    already established, just crossing the boundary in the direction
    Conversation -> Knowledge instead.
    """
    return PromoteMessageToFact(
        message_repository=SqlAlchemyMessageRepository(session),
        add_fact=build_add_fact(session),
    )
