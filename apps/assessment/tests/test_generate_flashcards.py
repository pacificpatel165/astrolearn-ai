"""End-to-end test for the GenerateFlashcards use case.

Same wiring shape as `test_generate_quiz.py` — see that module's own
docstring.
"""

from __future__ import annotations

import pytest

from apps.ai_intelligence.use_cases import GenerateFlashcardFront
from apps.assessment.use_cases import GenerateFlashcards, GenerateFlashcardsRequest
from apps.knowledge.use_cases import ListFactsByTopic
from domains.ai_intelligence.src.exceptions import LLMProviderError
from domains.ai_intelligence.tests.fakes.fake_llm_client import FakeLLMClient
from domains.assessment.tests.repositories.in_memory_flashcard_repository import (
    InMemoryFlashcardRepository,
)
from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.value_objects import FactContent, Topic
from domains.knowledge.tests.repositories.in_memory_fact_repository import (
    InMemoryFactRepository,
)


def _seed_fact(
    fact_repository: InMemoryFactRepository,
    content: str = "Mars has two moons.",
    topic: str = "Mars",
) -> Fact:
    fact = Fact.create(
        content=FactContent.from_string(content), topic=Topic.from_string(topic)
    )
    fact_repository.save(fact)
    return fact


def _make_generate_flashcards(
    *, fact_repository: InMemoryFactRepository, llm_client, flashcard_repository
) -> GenerateFlashcards:
    return GenerateFlashcards(
        list_facts_by_topic=ListFactsByTopic(repository=fact_repository),
        generate_flashcard_front=GenerateFlashcardFront(llm_client=llm_client),
        repository=flashcard_repository,
    )


class TestGenerateFlashcards:
    def test_generates_one_flashcard_per_fact_in_the_topic(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        _seed_fact(fact_repository, "Mars has a thin atmosphere.", "Mars")
        llm_client = FakeLLMClient(
            responses=[
                "How many moons does Mars have?",
                "What is Mars's atmosphere like?",
            ]
        )
        generate_flashcards = _make_generate_flashcards(
            fact_repository=fact_repository,
            llm_client=llm_client,
            flashcard_repository=InMemoryFlashcardRepository(),
        )

        result = generate_flashcards.execute(
            GenerateFlashcardsRequest(topic="Mars", max_count=10)
        )

        assert len(result.flashcards) == 2
        assert result.skipped == []

    def test_back_is_always_the_facts_own_content(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        llm_client = FakeLLMClient(responses=["How many moons does Mars have?"])
        generate_flashcards = _make_generate_flashcards(
            fact_repository=fact_repository,
            llm_client=llm_client,
            flashcard_repository=InMemoryFlashcardRepository(),
        )

        result = generate_flashcards.execute(
            GenerateFlashcardsRequest(topic="Mars", max_count=10)
        )

        assert result.flashcards[0].back == "Mars has two moons."

    def test_saves_every_flashcard_to_the_repository(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository)
        llm_client = FakeLLMClient(responses=["How many moons does Mars have?"])
        flashcard_repository = InMemoryFlashcardRepository()
        generate_flashcards = _make_generate_flashcards(
            fact_repository=fact_repository,
            llm_client=llm_client,
            flashcard_repository=flashcard_repository,
        )

        result = generate_flashcards.execute(
            GenerateFlashcardsRequest(topic="Mars", max_count=10)
        )

        assert flashcard_repository.find_all() == result.flashcards

    def test_skips_a_fact_whose_response_is_not_phrased_as_a_question(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        _seed_fact(fact_repository, "Mars has a thin atmosphere.", "Mars")
        llm_client = FakeLLMClient(
            responses=["How many moons does Mars have?", "Mars has a thin atmosphere."]
        )
        generate_flashcards = _make_generate_flashcards(
            fact_repository=fact_repository,
            llm_client=llm_client,
            flashcard_repository=InMemoryFlashcardRepository(),
        )

        result = generate_flashcards.execute(
            GenerateFlashcardsRequest(topic="Mars", max_count=10)
        )

        assert len(result.flashcards) == 1
        assert len(result.skipped) == 1
        assert result.skipped[0].reason == "malformed_response"

    def test_caps_silently_when_max_count_exceeds_available_facts(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        llm_client = FakeLLMClient(responses=["How many moons does Mars have?"])
        generate_flashcards = _make_generate_flashcards(
            fact_repository=fact_repository,
            llm_client=llm_client,
            flashcard_repository=InMemoryFlashcardRepository(),
        )

        result = generate_flashcards.execute(
            GenerateFlashcardsRequest(topic="Mars", max_count=10)
        )

        assert len(result.flashcards) == 1
        assert result.available_count == 1

    def test_samples_down_to_max_count_when_more_facts_are_available(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        _seed_fact(fact_repository, "Mars has a thin atmosphere.", "Mars")
        _seed_fact(fact_repository, "Mars is the fourth planet.", "Mars")
        llm_client = FakeLLMClient(
            responses=[
                "How many moons does Mars have?",
                "What is Mars's atmosphere like?",
            ]
        )
        generate_flashcards = _make_generate_flashcards(
            fact_repository=fact_repository,
            llm_client=llm_client,
            flashcard_repository=InMemoryFlashcardRepository(),
        )

        result = generate_flashcards.execute(
            GenerateFlashcardsRequest(topic="Mars", max_count=2)
        )

        assert len(result.flashcards) == 2
        assert result.available_count == 3

    def test_raises_value_error_when_max_count_is_zero(self) -> None:
        generate_flashcards = _make_generate_flashcards(
            fact_repository=InMemoryFactRepository(),
            llm_client=FakeLLMClient(),
            flashcard_repository=InMemoryFlashcardRepository(),
        )

        with pytest.raises(ValueError, match="max_count"):
            generate_flashcards.execute(
                GenerateFlashcardsRequest(topic="Mars", max_count=0)
            )

    def test_returns_an_empty_result_when_the_topic_has_no_facts(self) -> None:
        generate_flashcards = _make_generate_flashcards(
            fact_repository=InMemoryFactRepository(),
            llm_client=FakeLLMClient(),
            flashcard_repository=InMemoryFlashcardRepository(),
        )

        result = generate_flashcards.execute(
            GenerateFlashcardsRequest(topic="Mars", max_count=10)
        )

        assert result.flashcards == []
        assert result.skipped == []

    def test_returns_empty_flashcards_when_every_fact_fails_generation(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository)
        llm_client = FakeLLMClient(raises=LLMProviderError("Groq call failed: timeout"))
        generate_flashcards = _make_generate_flashcards(
            fact_repository=fact_repository,
            llm_client=llm_client,
            flashcard_repository=InMemoryFlashcardRepository(),
        )

        result = generate_flashcards.execute(
            GenerateFlashcardsRequest(topic="Mars", max_count=10)
        )

        assert result.flashcards == []
        assert len(result.skipped) == 1
        assert result.skipped[0].reason == "llm_provider_error"
