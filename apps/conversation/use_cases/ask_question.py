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

**Real bug found live (Batch 11 session, Prashant hit it asking "Tell
me about black hole"):** a broad, open-ended question got a Groq
(`gpt-oss-20b`) answer long enough to exceed `MessageContent.MAX_LENGTH`
(5000) — `MessageContent.from_string(answer)` raised
`InvalidMessageContentError`, which failed the *entire* turn even
though the learner's own question had already been saved. Fixed two
ways, both confirmed via AskUserQuestion: both prompt builders now ask
the LLM for a concise answer (reduces how often this happens, doesn't
guarantee it), and `_fit_to_message_content_limit` truncates with a
visible marker as a hard safety net before the answer is ever handed
to `MessageContent.from_string` — so a still-too-long response gets
saved (and returned) shortened, never crashes the turn.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from domains.ai_intelligence.src.ports import EmbeddingClient, LLMClient, VectorStore
from domains.ai_intelligence.src.ports.vector_store import SearchResult
from domains.conversation.src.aggregates import Conversation, Message
from domains.conversation.src.exceptions import (
    ConversationAccessDeniedError,
    ConversationNotFoundError,
)
from domains.conversation.src.repositories import (
    ConversationRepository,
    MessageRepository,
)
from domains.conversation.src.value_objects import (
    AnswerSource,
    ConversationId,
    MessageContent,
    MessageId,
    MessageRole,
)
from domains.knowledge.src.repositories import ChunkRepository, FactRepository
from domains.knowledge.src.value_objects import ChunkId, FactId

# Batch 09 (Prashant feedback: "doesn't retain history after asking a
# second question"): root cause was that Messages were always saved to
# the right Conversation, but never read back into the prompt — every
# answer was generated with zero memory of prior turns. Confirmed via
# AskUserQuestion: include roughly the last few turns, not the full
# conversation — bounded prompt size/cost as a session grows, still
# enough for an ordinary "tell me more about that" follow-up. 6 messages
# = 3 learner/assistant pairs; a plain module constant, not settings —
# this is a prompt-construction choice, not an external system limit
# the way `confidence_threshold` is.
_MAX_HISTORY_MESSAGES: Final = 6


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
    """Output for the Ask Question use case.

    `assistant_message_id` (Batch 12, "Promote-to-Fact workflow"): the
    GUI needs a real Message id to call `POST /messages/{id}/promote`
    against, and without exposing it here, a caller could only promote
    an answer already fetched back through `GetConversationHistory` —
    the just-received answer from this very call would have no id to
    promote until a reload/re-fetch happened.
    """

    conversation_id: ConversationId
    answer: str
    answer_source: AnswerSource
    assistant_message_id: MessageId


_HISTORY_SPEAKER_LABELS: Final = {
    MessageRole.LEARNER: "Learner",
    MessageRole.ASSISTANT: "Assistant",
}


def _format_history(history: list[Message]) -> str:
    """Render prior turns as plain "Speaker: text" lines, oldest first —
    just enough structure for the LLM to follow who said what. Not a
    structured chat-template format: `LLMClient.generate()` is a single
    string-in/string-out port (see its own docstring), not a
    messages-list API, so this stays a plain text block like the rest
    of the prompt.
    """
    return "\n".join(
        f"{_HISTORY_SPEAKER_LABELS[message.role]}: {message.content.value}"
        for message in history
    )


def _build_grounded_prompt(*, question: str, content: str, history: str) -> str:
    """Build the prompt for an above-threshold match — the LLM composes
    an answer from retrieved content, not a literal echo of it (ADR-013
    point 7: "LLM answer grounded in the retrieved Fact/Chunk").

    `history` is empty for a conversation's first turn — no block is
    added in that case, same reasoning a `None`/empty check gets used
    for elsewhere in this codebase rather than emitting an empty,
    label-only section.

    Batch 11 bug fix: "answer concisely" is a soft ask, not a hard
    ceiling — see `_fit_to_message_content_limit` for the hard one.
    """
    history_block = f"Conversation so far:\n{history}\n\n" if history else ""
    return (
        f"You are an astronomy learning assistant. Answer the "
        f"learner's question using the following retrieved content as "
        f"your source of truth — do not contradict it, and do not "
        f"introduce facts it doesn't support. Answer concisely, in a "
        f"few short paragraphs at most.\n\n"
        f"{history_block}"
        f'Retrieved content:\n"{content}"\n\n'
        f"Question: {question}\n\n"
        f"Answer conversationally, in your own words."
    )


def _build_general_knowledge_prompt(*, question: str, history: str) -> str:
    """Build the prompt for a below-threshold (or no-match) question —
    the LLM answers from its own general knowledge, no retrieved
    content in the prompt.

    Confirmed via AskUserQuestion: the disclaimer that this answer
    isn't sourced from ingested content is metadata only
    (`AnswerSource.GENERAL_KNOWLEDGE`, for a future GUI badge), not
    baked into the prompt — this is an ordinary, unqualified astronomy
    question.

    Batch 11 bug fix: "answer concisely" is a soft ask, not a hard
    ceiling — see `_fit_to_message_content_limit` for the hard one.
    """
    history_block = f"Conversation so far:\n{history}\n\n" if history else ""
    return (
        f"You are an astronomy learning assistant. Answer the "
        f"following question conversationally and accurately, using "
        f"your own general astronomy knowledge. Answer concisely, in a "
        f"few short paragraphs at most.\n\n"
        f"{history_block}"
        f"Question: {question}"
    )


# Batch 11 bug fix (Prashant hit this live: "Tell me about black hole"
# got a Groq answer long enough to exceed MessageContent.MAX_LENGTH,
# crashing the whole turn with a 422 even though the learner's own
# question had already been saved). The prompt builders above now ask
# for a concise answer, but that's a soft request the LLM can still
# ignore — this is the hard safety net: whatever comes back gets
# truncated to fit before it's ever handed to
# `MessageContent.from_string`, so a still-too-long response degrades
# to a shortened, clearly-marked answer instead of failing outright.
_TRUNCATION_MARKER: Final = " (answer truncated)"


def _fit_to_message_content_limit(answer: str) -> str:
    """Truncate `answer` to fit `MessageContent.MAX_LENGTH`, if needed,
    with a visible marker (confirmed via AskUserQuestion) so a learner
    can tell the answer was cut short rather than reading a sentence
    that just stops mid-thought with no explanation.
    """
    if len(answer) <= MessageContent.MAX_LENGTH:
        return answer

    available_length = MessageContent.MAX_LENGTH - len(_TRUNCATION_MARKER)
    return answer[:available_length].rstrip() + _TRUNCATION_MARKER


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

        # Read history *before* saving this turn's own learner message —
        # otherwise the just-saved message would show up in its own
        # prompt's "Conversation so far" block. Capped to the last
        # `_MAX_HISTORY_MESSAGES`, oldest-first (Batch 09).
        prior_messages = self._message_repository.find_by_conversation_id(
            conversation.id
        )
        recent_history = prior_messages[-_MAX_HISTORY_MESSAGES:]

        learner_message = Message.create(
            conversation_id=conversation.id,
            role=MessageRole.LEARNER,
            content=MessageContent.from_string(request.question),
        )
        self._message_repository.save(learner_message)

        answer, answer_source = self._generate_answer(request.question, recent_history)
        # Hard safety net (Batch 11 bug fix) — see
        # `_fit_to_message_content_limit`'s own docstring. Applied to
        # `answer` itself, not just the Message's content, so the
        # truncated text is also what this call returns to the caller —
        # the immediate response and what a later resume/history fetch
        # shows must always match.
        answer = _fit_to_message_content_limit(answer)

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
            assistant_message_id=assistant_message.id,
        )

    def _resolve_conversation(self, request: AskQuestionRequest) -> Conversation:
        """Start a new Conversation, or load the one the caller named.

        Raises:
            ConversationNotFoundError: If `conversation_id` was given
                but doesn't resolve to a real Conversation.
            ConversationAccessDeniedError: Batch 11 — if `conversation_id`
                resolves to a real Conversation, but one that belongs to
                a different learner than `request.learner_id`.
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

        if found_conversation.learner_id != request.learner_id:
            raise ConversationAccessDeniedError(
                f"Conversation '{request.conversation_id}' does not "
                f"belong to this caller."
            )

        return found_conversation

    def _generate_answer(
        self, question: str, history: list[Message]
    ) -> tuple[str, AnswerSource]:
        """Embed the question, search Qdrant, and answer either grounded
        in the top match or from general knowledge — the confidence
        guard itself (ADR-013 point 7).
        """
        vector = self._embedding_client.embed(question)
        results = self._vector_store.search(vector=vector, limit=1)

        if not results or results[0].score < self._confidence_threshold:
            return self._answer_from_general_knowledge(question, history)

        return self._answer_from_match(
            question=question, match=results[0], history=history
        )

    def _answer_from_match(
        self, *, question: str, match: SearchResult, history: list[Message]
    ) -> tuple[str, AnswerSource]:
        """Ground an answer in the top match's real content — falling
        back to general knowledge if the matched row no longer exists
        (e.g. deleted from Postgres after being indexed; Qdrant and
        Postgres can drift, ADR-013 Decision point 6's own trade-off).
        """
        content = self._resolve_content(match)

        if content is None:
            return self._answer_from_general_knowledge(question, history)

        prompt = _build_grounded_prompt(
            question=question, content=content, history=_format_history(history)
        )
        answer = self._llm_client.generate(prompt)
        answer_source = (
            AnswerSource.FACT if match.source_type == "fact" else AnswerSource.CHUNK
        )

        return answer, answer_source

    def _answer_from_general_knowledge(
        self, question: str, history: list[Message]
    ) -> tuple[str, AnswerSource]:
        prompt = _build_general_knowledge_prompt(
            question=question, history=_format_history(history)
        )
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
