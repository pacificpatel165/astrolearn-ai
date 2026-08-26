"""End-to-end tests for the AskQuestion use case (Batch 07, ADR-013
point 7).
"""

from __future__ import annotations

import pytest

from apps.conversation.use_cases import AskQuestion, AskQuestionRequest
from apps.conversation.use_cases.ask_question import _MAX_HISTORY_MESSAGES
from domains.conversation.src.value_objects import MessageContent
from domains.ai_intelligence.src.ports.vector_store import SearchResult
from domains.ai_intelligence.tests.fakes.fake_embedding_client import (
    FakeEmbeddingClient,
)
from domains.ai_intelligence.tests.fakes.fake_llm_client import FakeLLMClient
from domains.ai_intelligence.tests.fakes.fake_vector_store import FakeVectorStore
from domains.conversation.src.aggregates import Conversation
from domains.conversation.src.exceptions import (
    ConversationAccessDeniedError,
    ConversationNotFoundError,
)
from domains.conversation.src.value_objects import (
    AnswerSource,
    ConversationId,
    MessageRole,
)
from domains.conversation.tests.repositories.in_memory_conversation_repository import (
    InMemoryConversationRepository,
)
from domains.conversation.tests.repositories.in_memory_message_repository import (
    InMemoryMessageRepository,
)
from domains.knowledge.src.aggregates import Chunk, Fact
from domains.knowledge.src.value_objects import (
    ChunkContent,
    DocumentId,
    FactContent,
    Topic,
)
from domains.knowledge.tests.repositories.in_memory_chunk_repository import (
    InMemoryChunkRepository,
)
from domains.knowledge.tests.repositories.in_memory_fact_repository import (
    InMemoryFactRepository,
)

_CONFIDENCE_THRESHOLD = 0.5


@pytest.fixture
def conversation_repository() -> InMemoryConversationRepository:
    return InMemoryConversationRepository()


@pytest.fixture
def message_repository() -> InMemoryMessageRepository:
    return InMemoryMessageRepository()


@pytest.fixture
def fact_repository() -> InMemoryFactRepository:
    return InMemoryFactRepository()


@pytest.fixture
def chunk_repository() -> InMemoryChunkRepository:
    return InMemoryChunkRepository()


@pytest.fixture
def embedding_client() -> FakeEmbeddingClient:
    return FakeEmbeddingClient()


def _make_ask_question(
    *,
    conversation_repository: InMemoryConversationRepository,
    message_repository: InMemoryMessageRepository,
    fact_repository: InMemoryFactRepository,
    chunk_repository: InMemoryChunkRepository,
    embedding_client: FakeEmbeddingClient,
    vector_store: FakeVectorStore,
    llm_client: FakeLLMClient,
    confidence_threshold: float = _CONFIDENCE_THRESHOLD,
) -> AskQuestion:
    return AskQuestion(
        conversation_repository=conversation_repository,
        message_repository=message_repository,
        fact_repository=fact_repository,
        chunk_repository=chunk_repository,
        embedding_client=embedding_client,
        vector_store=vector_store,
        llm_client=llm_client,
        confidence_threshold=confidence_threshold,
    )


class TestNewConversation:
    def test_starts_a_new_conversation_when_none_is_given(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(responses=["Mars is the fourth planet."])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        result = use_case.execute(
            AskQuestionRequest(question="What is Mars?", learner_id="learner-1")
        )

        conversation = conversation_repository.find_by_id(result.conversation_id)
        assert conversation is not None
        assert conversation.learner_id == "learner-1"

    def test_saves_both_the_learner_and_assistant_messages(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(responses=["Mars is the fourth planet."])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        result = use_case.execute(
            AskQuestionRequest(question="What is Mars?", learner_id="learner-1")
        )

        messages = message_repository.find_by_conversation_id(result.conversation_id)
        assert [message.role for message in messages] == [
            MessageRole.LEARNER,
            MessageRole.ASSISTANT,
        ]
        assert messages[0].content.value == "What is Mars?"
        assert messages[0].answer_source is None
        assert messages[1].content.value == "Mars is the fourth planet."
        assert messages[1].answer_source == AnswerSource.GENERAL_KNOWLEDGE
        # Batch 12: the result must expose the real assistant Message id
        # so the GUI can promote it without a separate history fetch.
        assert result.assistant_message_id == messages[1].id


class TestExistingConversation:
    def test_resumes_the_given_conversation(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        existing = Conversation.create(learner_id="learner-1")
        conversation_repository.save(existing)
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(responses=["Its moons are Phobos and Deimos."])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        result = use_case.execute(
            AskQuestionRequest(
                question="What about its moons?",
                learner_id="learner-1",
                conversation_id=existing.id,
            )
        )

        assert result.conversation_id == existing.id
        messages = message_repository.find_by_conversation_id(existing.id)
        assert len(messages) == 2

    def test_raises_when_conversation_id_does_not_exist(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(responses=["unused"])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        with pytest.raises(ConversationNotFoundError):
            use_case.execute(
                AskQuestionRequest(
                    question="What is Mars?",
                    learner_id="learner-1",
                    conversation_id=ConversationId.new(),
                )
            )

    def test_raises_when_conversation_belongs_to_a_different_learner(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        """Batch 11 (AskUserQuestion): a real conversation_id that
        belongs to someone else must not resolve — it's a different
        failure than 'doesn't exist' (ConversationAccessDeniedError,
        not ConversationNotFoundError), since the caller shouldn't
        learn anything about it either way."""
        existing = Conversation.create(learner_id="learner-1")
        conversation_repository.save(existing)
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(responses=["unused"])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        with pytest.raises(ConversationAccessDeniedError):
            use_case.execute(
                AskQuestionRequest(
                    question="What about its moons?",
                    learner_id="learner-2",
                    conversation_id=existing.id,
                )
            )


class TestConfidenceGuard:
    def test_above_threshold_fact_match_grounds_the_answer(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        fact = Fact.create(
            content=FactContent.from_string("Mars has two moons: Phobos and Deimos."),
            topic=Topic.from_string("Mars"),
        )
        fact_repository.save(fact)
        vector_store = FakeVectorStore(
            search_results=[
                SearchResult(
                    source_type="fact", source_id=str(fact.id), topic="Mars", score=0.9
                )
            ]
        )
        llm_client = FakeLLMClient(responses=["Mars has two moons."])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        result = use_case.execute(
            AskQuestionRequest(
                question="How many moons does Mars have?", learner_id="l1"
            )
        )

        assert result.answer_source == AnswerSource.FACT
        assert fact.content.value in llm_client.prompts_received[0]

    def test_above_threshold_chunk_match_grounds_the_answer(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        chunk = Chunk.create(
            document_id=DocumentId.new(),
            sequence_number=0,
            content=ChunkContent.from_string("Black holes warp spacetime."),
        )
        chunk_repository.save_many([chunk])
        vector_store = FakeVectorStore(
            search_results=[
                SearchResult(
                    source_type="chunk", source_id=str(chunk.id), topic=None, score=0.8
                )
            ]
        )
        llm_client = FakeLLMClient(
            responses=["Black holes warp spacetime around them."]
        )
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        result = use_case.execute(
            AskQuestionRequest(question="What do black holes do?", learner_id="l1")
        )

        assert result.answer_source == AnswerSource.CHUNK
        assert chunk.content.value in llm_client.prompts_received[0]

    def test_below_threshold_falls_back_to_general_knowledge(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        vector_store = FakeVectorStore(
            search_results=[
                SearchResult(
                    source_type="fact",
                    source_id="11111111-1111-1111-1111-111111111111",
                    topic="Mars",
                    score=0.1,
                )
            ]
        )
        llm_client = FakeLLMClient(responses=["A general knowledge answer."])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        result = use_case.execute(
            AskQuestionRequest(question="What is Mars?", learner_id="l1")
        )

        assert result.answer_source == AnswerSource.GENERAL_KNOWLEDGE
        # Below-threshold: the prompt must never carry "Retrieved
        # content" (the grounded-prompt marker) — a below-threshold
        # match's content must not be resolved or included at all.
        assert "Retrieved content" not in llm_client.prompts_received[0]

    def test_no_hits_falls_back_to_general_knowledge(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(responses=["A general knowledge answer."])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        result = use_case.execute(
            AskQuestionRequest(question="What is Mars?", learner_id="l1")
        )

        assert result.answer_source == AnswerSource.GENERAL_KNOWLEDGE

    def test_match_above_threshold_but_source_row_deleted_falls_back(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        """A Qdrant hit above threshold whose source_id no longer
        resolves in Postgres (deleted after indexing) must fall back to
        general knowledge rather than crash or ground on nothing."""
        vector_store = FakeVectorStore(
            search_results=[
                SearchResult(
                    source_type="fact",
                    source_id="11111111-1111-1111-1111-111111111111",
                    topic="Mars",
                    score=0.9,
                )
            ]
        )
        llm_client = FakeLLMClient(responses=["A general knowledge answer."])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        result = use_case.execute(
            AskQuestionRequest(question="What is Mars?", learner_id="l1")
        )

        assert result.answer_source == AnswerSource.GENERAL_KNOWLEDGE

    def test_embeds_the_question(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(responses=["An answer."])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        use_case.execute(AskQuestionRequest(question="What is Mars?", learner_id="l1"))

        assert embedding_client.texts_received == ["What is Mars?"]


class TestConversationHistory:
    """Batch 09 (Prashant feedback: a second question in the same
    conversation got an answer with no memory of the first). Covers the
    prompt actually carrying prior turns, capped at `_MAX_HISTORY_MESSAGES`.
    """

    def test_first_turn_has_no_history_block(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(responses=["Mars is the fourth planet."])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        use_case.execute(AskQuestionRequest(question="What is Mars?", learner_id="l1"))

        assert "Conversation so far" not in llm_client.prompts_received[0]

    def test_second_turn_includes_the_first_turn_in_the_prompt(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        existing = Conversation.create(learner_id="l1")
        conversation_repository.save(existing)
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(
            responses=["Mars is the fourth planet.", "It has two moons."]
        )
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        use_case.execute(
            AskQuestionRequest(
                question="What is Mars?",
                learner_id="l1",
                conversation_id=existing.id,
            )
        )
        use_case.execute(
            AskQuestionRequest(
                question="What about its moons?",
                learner_id="l1",
                conversation_id=existing.id,
            )
        )

        second_prompt = llm_client.prompts_received[1]
        assert "Conversation so far" in second_prompt
        assert "What is Mars?" in second_prompt
        assert "Mars is the fourth planet." in second_prompt

    def test_history_is_capped_at_max_history_messages(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        """Enough prior turns to exceed the cap — the oldest turn must
        drop out of the prompt, not just get truncated silently
        somewhere unverified."""
        existing = Conversation.create(learner_id="l1")
        conversation_repository.save(existing)
        vector_store = FakeVectorStore(search_results=[])
        # Two more turns than the cap holds as pairs: by the final turn,
        # prior_messages has more than `_MAX_HISTORY_MESSAGES` entries,
        # so the earliest exchange is guaranteed to fall outside the
        # `[-_MAX_HISTORY_MESSAGES:]` window, not just sit at its edge.
        turn_count = (_MAX_HISTORY_MESSAGES // 2) + 2
        responses = [f"Answer {index}." for index in range(turn_count)]
        llm_client = FakeLLMClient(responses=responses)
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        for index in range(turn_count):
            use_case.execute(
                AskQuestionRequest(
                    question=f"Question {index}?",
                    learner_id="l1",
                    conversation_id=existing.id,
                )
            )

        last_prompt = llm_client.prompts_received[-1]
        assert "Question 0?" not in last_prompt
        assert f"Question {turn_count - 2}?" in last_prompt


class TestAnswerLengthSafetyNet:
    """Batch 11 bug fix: a real Groq answer for "Tell me about black
    hole" exceeded MessageContent.MAX_LENGTH (5000), crashing the whole
    turn with a 422 even though the learner's own question had already
    been saved. Confirmed via AskUserQuestion: a concise-answer prompt
    instruction (soft) plus truncation-with-a-marker as a hard safety
    net before MessageContent.from_string is ever called.
    """

    def test_prompts_ask_the_llm_for_a_concise_answer(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(responses=["A short answer."])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        use_case.execute(AskQuestionRequest(question="What is Mars?", learner_id="l1"))

        assert "concise" in llm_client.prompts_received[0].lower()

    def test_an_answer_over_the_limit_is_truncated_with_a_marker_not_rejected(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        overly_long_answer = "x" * (MessageContent.MAX_LENGTH + 500)
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(responses=[overly_long_answer])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        # Must not raise InvalidMessageContentError — that's the actual
        # bug this test guards against.
        result = use_case.execute(
            AskQuestionRequest(question="Tell me about black holes.", learner_id="l1")
        )

        assert len(result.answer) <= MessageContent.MAX_LENGTH
        assert result.answer.endswith("(answer truncated)")

        messages = message_repository.find_by_conversation_id(result.conversation_id)
        assert messages[1].content.value == result.answer

    def test_an_answer_within_the_limit_is_returned_unchanged(
        self,
        conversation_repository: InMemoryConversationRepository,
        message_repository: InMemoryMessageRepository,
        fact_repository: InMemoryFactRepository,
        chunk_repository: InMemoryChunkRepository,
        embedding_client: FakeEmbeddingClient,
    ) -> None:
        vector_store = FakeVectorStore(search_results=[])
        llm_client = FakeLLMClient(responses=["A perfectly ordinary answer."])
        use_case = _make_ask_question(
            conversation_repository=conversation_repository,
            message_repository=message_repository,
            fact_repository=fact_repository,
            chunk_repository=chunk_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
            llm_client=llm_client,
        )

        result = use_case.execute(
            AskQuestionRequest(question="What is Mars?", learner_id="l1")
        )

        assert result.answer == "A perfectly ordinary answer."
