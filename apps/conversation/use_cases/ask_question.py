"""AskQuestion Use Case — apps/conversation's Application layer.

Conversation's first and, so far, only use case (ADR-012, ADR-013
point 7): a learner asks a question, the answer comes back grounded in
ingested content when a confident match exists, or from the LLM's own
general knowledge otherwise — either way, both turns are persisted as
Messages on a Conversation.

No status machine to fail into, same reasoning `IndexFact`'s own
docstring gives (AI Intelligence, Batch 05) — `execute()` has no
try/except of its own; `EmbeddingException`/`VectorStoreException`/
`LLMProviderError` all propagate uncaught to the caller (the HTTP
router, which lets FastAPI's default 500 handling take it, same as any
other unmapped infrastructure failure in this codebase).
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.ai_intelligence.src.ports import EmbeddingClient, LLMClient, VectorStore
from domains.ai_intelligence.src.ports.vector_store import SearchResult
from domains.conversation.src.aggregates import Conversation, Message
from domains.conversation.src.exceptions import ConversationNotFoundError
from domains.conversation.src.repositories import (
    ConversationRepository,
    MessageRepository,
)
from domains.conversation.src.value_objects import (
    AnswerSource,
    ConversationId,
    MessageContent,
    MessageRole,
)
from domains.knowledge.src.repositories import ChunkRepository, FactRepository
from domains.knowledge.src.value_objects import ChunkId, FactId


@dataclass(frozen=True, slots=True)
class AskQuestionRequest:
    """Input for the Ask Question use case.

    `learner_id` is always supplied (the caller's own authenticated
    identity, opaque here — see `Conversation`'s own docstring for why)
    even when `conversation_id` is given, so the request shape doesn't
    change between "start a new conversation" and "continue one" —
    only `conversation_id`'s presence does. `conversation_id` optional
    — confirmed via AskUserQuestion: `None` starts a fresh Conversation,
    a real id resumes an existing one (ADR-012's "multi-turn with
    stored history").
    """

    question: str
    learner_id: str
    conversation_id: ConversationId | None = None


@dataclass(frozen=True, slots=True)
class AskQuestionResult:
    """Output for the Ask Question use case."""

    conversation_id: ConversationId
    answer: str
    answer_source: AnswerSource


def _build_grounded_prompt(*, question: str, content: str) -> str:
    """Build the prompt for an above-threshold match — the LLM composes
    an answer from retrieved content, not a literal echo of it (ADR-013
    point 7: "LLM answer grounded in the retrieved Fact/Chunk").
    """
    return (
        f"You are an astronomy learning assistant. Answer the "
        f"learner's question using the following retrieved content as "
        f"your source of truth — do not contradict it, and do not "
        f"introduce facts it doesn't support.\n\n"
        f'Retrieved content:\n"{content}"\n\n'
        f"Question: {question}\n\n"
        f"Answer conversationally, in your own words."
    )


def _build_general_knowledge_prompt(*, question: str) -> str:
    """Build the prompt for a below-threshold (or no-match) question —
    the LLM answers from its own general knowledge, no retrieved
    content in the prompt.

    Confirmed via AskUserQuestion: the disclaimer that this answer
    isn't sourced from ingested content is metadata only
    (`AnswerSource.GENERAL_KNOWLEDGE`, for a future GUI badge), not
    baked into the prompt — this is an ordinary, unqualified astronomy
    question.
    """
    return (
        f"You are an astronomy learning assistant. Answer the "
        f"following question conversationally and accurately, using "
        f"your own general astronomy knowledge.\n\n"
        f"Question: {question}"
    )


class AskQuestion:
    """Orchestrates Ask Question — start to finish."""

    def __init__(
        self,
        *,
        conversation_repository: ConversationRepository,
        message_repository: MessageRepository,
        fact_repository: FactRepository,
        chunk_repository: ChunkRepository,
        embedding_client: EmbeddingClient,
        vector_store: VectorStore,
        llm_client: LLMClient,
        confidence_threshold: float,
    ) -> None:
        """Initialize with the ports this use case depends on, plus the
        confidence threshold (ADR-013 point 7) — a plain value, not a
        port, since it's config the caller reads from settings, not a
        capability to call out to.
        """
        self._conversation_repository = conversation_repository
        self._message_repository = message_repository
        self._fact_repository = fact_repository
        self._chunk_repository = chunk_repository
        self._embedding_client = embedding_client
        self._vector_store = vector_store
        self._llm_client = llm_client
        self._confidence_threshold = confidence_threshold

    def execute(self, request: AskQuestionRequest) -> AskQuestionResult:
        """Answer one question, persisting both turns of the exchange."""
        conversation = self._resolve_conversation(request)

        learner_message = Message.create(
            conversation_id=conversation.id,
            role=MessageRole.LEARNER,
            content=MessageContent.from_string(request.question),
        )
        self._message_repository.save(learner_message)

        answer, answer_source = self._generate_answer(request.question)

        assistant_message = Message.create(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content=MessageContent.from_string(answer),
            answer_source=answer_source,
        )
        self._message_repository.save(assistant_message)

        return AskQuestionResult(
            conversation_id=conversation.id,
            answer=answer,
            answer_source=answer_source,
        )

    def _resolve_conversation(self, request: AskQuestionRequest) -> Conversation:
        """Start a new Conversation, or load the one the caller named.

        Raises:
            ConversationNotFoundError: If `conversation_id` was given
                but doesn't resolve to a real Conversation.
        """
        if request.conversation_id is None:
            new_conversation = Conversation.create(learner_id=request.learner_id)
            self._conversation_repository.save(new_conversation)
            return new_conversation

        found_conversation = self._conversation_repository.find_by_id(
            request.conversation_id
        )

        if found_conversation is None:
            raise ConversationNotFoundError(
                f"No Conversation found with id '{request.conversation_id}'."
            )

        return found_conversation

    def _generate_answer(self, question: str) -> tuple[str, AnswerSource]:
        """Embed the question, search Qdrant, and answer either grounded
        in the top match or from general knowledge — the confidence
        guard itself (ADR-013 point 7).
        """
        vector = self._embedding_client.embed(question)
        results = self._vector_store.search(vector=vector, limit=1)

        if not results or results[0].score < self._confidence_threshold:
            return self._answer_from_general_knowledge(question)

        return self._answer_from_match(question=question, match=results[0])

    def _answer_from_match(
        self, *, question: str, match: SearchResult
    ) -> tuple[str, AnswerSource]:
        """Ground an answer in the top match's real content — falling
        back to general knowledge if the matched row no longer exists
        (e.g. deleted from Postgres after being indexed; Qdrant and
        Postgres can drift, ADR-013 Decision point 6's own trade-off).
        """
        content = self._resolve_content(match)

        if content is None:
            return self._answer_from_general_knowledge(question)

        prompt = _build_grounded_prompt(question=question, content=content)
        answer = self._llm_client.generate(prompt)
        answer_source = (
            AnswerSource.FACT if match.source_type == "fact" else AnswerSource.CHUNK
        )

        return answer, answer_source

    def _answer_from_general_knowledge(self, question: str) -> tuple[str, AnswerSource]:
        prompt = _build_general_knowledge_prompt(question=question)
        answer = self._llm_client.generate(prompt)

        return answer, AnswerSource.GENERAL_KNOWLEDGE

    def _resolve_content(self, match: SearchResult) -> str | None:
        """Look up the real content a Qdrant match's bare `source_id`
        refers to — Postgres remains the single source of truth for
        Chunk/Fact text (ADR-013 Decision point 6), Qdrant only ever
        held the vector and a `source_id` pointer to it.
        """
        if match.source_type == "fact":
            fact = self._fact_repository.find_by_id(FactId.from_string(match.source_id))
            return fact.content.value if fact is not None else None

        chunk = self._chunk_repository.find_by_id(ChunkId.from_string(match.source_id))
        return chunk.content.value if chunk is not None else None
