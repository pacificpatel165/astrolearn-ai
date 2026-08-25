"""Composition Root for apps/ai_intelligence — wires real adapters
together.

Same role `apps/identity/composition.py`/`apps/knowledge/composition.py`
play for their domains: the one file allowed to import concrete
infrastructure classes (`infrastructure.ai_provider`) on behalf of this
domain's application layer. `GenerateText` itself only ever depends on
`LLMClient`, never on `infrastructure/` directly.

Unlike `apps/identity`/`apps/knowledge`, `build_llm_client()` doesn't
take a `Session` — an LLM provider call has no database unit-of-work to
participate in, so there's nothing to scope per-request the way a
SQLAlchemy session is. It reads `get_settings()` directly instead,
same as any other process-wide (not per-request) configuration.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from domains.ai_intelligence.src.ports import EmbeddingClient, LLMClient, VectorStore
from infrastructure.ai_provider import GeminiLLMClient, GroqLLMClient, StubLLMClient
from infrastructure.config import get_settings
from infrastructure.embedding import SentenceTransformersEmbeddingClient
from infrastructure.persistence import SqlAlchemyFactRepository
from infrastructure.vector_store import QdrantVectorStoreClient

from .use_cases import (
    GenerateFlashcardFront,
    GenerateQuizQuestion,
    GenerateText,
    IndexFact,
)


def build_llm_client() -> LLMClient:
    """Wire the real LLMClient adapter selected by
    `AI_PROVIDER__PROVIDER` — or the stub, if
    `AI_PROVIDER__SKIP_LLM_CALLS=true`.

    The stub check happens first and short-circuits: skipping means
    "don't call any provider," not "call whichever provider is
    configured, but pretend." `validate_settings()`
    (infrastructure/config/validators.py) already guarantees `provider`
    is one of the two known values by the time this runs, so no
    `else`/fallback branch is needed here for an unrecognized provider.
    """
    settings = get_settings().ai_provider

    if settings.skip_llm_calls:
        return StubLLMClient()

    if settings.provider == "groq":
        return GroqLLMClient(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            timeout_seconds=settings.request_timeout_seconds,
        )

    return GeminiLLMClient(
        api_key=settings.gemini_api_key,
        model=settings.gemini_model,
        timeout_seconds=settings.request_timeout_seconds,
    )


def build_generate_text() -> GenerateText:
    """Wire a fully real GenerateText use case."""
    llm_client = build_llm_client()

    return GenerateText(llm_client=llm_client)


def build_generate_flashcard_front() -> GenerateFlashcardFront:
    """Wire a fully real GenerateFlashcardFront use case.

    Batch-02.
    """
    llm_client = build_llm_client()

    return GenerateFlashcardFront(llm_client=llm_client)


def build_generate_quiz_question() -> GenerateQuizQuestion:
    """Wire a fully real GenerateQuizQuestion use case.

    Batch-02.
    """
    llm_client = build_llm_client()

    return GenerateQuizQuestion(llm_client=llm_client)


def build_embedding_client() -> EmbeddingClient:
    """Wire the real EmbeddingClient adapter.

    Batch 05. Unlike `build_llm_client`, there's no provider switch —
    ADR-013 Decision point 5 committed to local `sentence-transformers`
    only, no hosted alternative wired up.
    """
    return SentenceTransformersEmbeddingClient()


def build_vector_store() -> VectorStore:
    """Wire the real VectorStore adapter.

    Batch 05. Reads `get_settings()` directly, same as
    `build_llm_client` — Qdrant has no per-request unit-of-work to
    participate in.
    """
    settings = get_settings().vector_store

    return QdrantVectorStoreClient(
        host=settings.host,
        port=settings.port,
        collection_name=settings.collection_name,
        vector_size=settings.vector_size,
    )


def build_index_fact(session: Session) -> IndexFact:
    """Wire a fully real IndexFact use case for one unit of work.

    Batch 05. Takes a `Session`, unlike this file's other `build_*`
    functions — `FactRepository` needs one to look the Fact up
    (same reasoning `apps/knowledge/composition.py`'s builders take
    one); `EmbeddingClient`/`VectorStore` don't participate in that
    unit of work, same as `build_llm_client`.
    """
    fact_repository = SqlAlchemyFactRepository(session)
    embedding_client = build_embedding_client()
    vector_store = build_vector_store()

    return IndexFact(
        fact_repository=fact_repository,
        embedding_client=embedding_client,
        vector_store=vector_store,
    )
