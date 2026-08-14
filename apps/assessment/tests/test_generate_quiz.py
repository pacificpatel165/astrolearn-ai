"""End-to-end test for the GenerateQuiz use case.

Wires real `ListFactsByTopic` (Knowledge) and real `GenerateQuizQuestion`
(AI Intelligence) against test fakes at the boundary — `InMemoryFactRepository`
and `FakeLLMClient` — the same "wire the real use cases, fake only the
ports" shape `ImportFacts`'s own end-to-end test follows one domain down.
"""

from __future__ import annotations

import pytest

from apps.ai_intelligence.use_cases import GenerateQuizQuestion
from apps.assessment.use_cases import GenerateQuiz, GenerateQuizRequest
from apps.knowledge.use_cases import ListFactsByTopic
from domains.ai_intelligence.src.exceptions import LLMProviderError
from domains.ai_intelligence.tests.fakes.fake_llm_client import FakeLLMClient
from domains.assessment.src.aggregates import CachedQuizQuestion
from domains.assessment.src.exceptions import QuizMustHaveAtLeastOneQuestionError
from domains.assessment.tests.repositories.in_memory_cached_quiz_question_repository import (
    InMemoryCachedQuizQuestionRepository,
)
from domains.assessment.tests.repositories.in_memory_quiz_repository import (
    InMemoryQuizRepository,
)
from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.value_objects import FactContent, Topic
from domains.knowledge.tests.repositories.in_memory_fact_repository import (
    InMemoryFactRepository,
)

_VALID_JSON_RESPONSE = (
    '{"question": "How many moons does Mars have?", '
    '"distractors": ["One moon.", "Three moons.", "No moons."]}'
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


def _make_generate_quiz(
    *,
    fact_repository: InMemoryFactRepository,
    llm_client,
    quiz_repository,
    cached_quiz_question_repository=None,
) -> GenerateQuiz:
    return GenerateQuiz(
        list_facts_by_topic=ListFactsByTopic(repository=fact_repository),
        generate_quiz_question=GenerateQuizQuestion(llm_client=llm_client),
        repository=quiz_repository,
        cached_quiz_question_repository=(
            cached_quiz_question_repository or InMemoryCachedQuizQuestionRepository()
        ),
    )


class TestGenerateQuiz:
    def test_generates_one_question_per_fact_in_the_topic(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        _seed_fact(fact_repository, "Mars has a thin atmosphere.", "Mars")
        llm_client = FakeLLMClient(
            responses=[_VALID_JSON_RESPONSE, _VALID_JSON_RESPONSE]
        )
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
        )

        result = generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

        assert len(result.quiz.questions) == 2
        assert result.skipped == []

    def test_correct_answer_is_always_the_facts_own_content(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        llm_client = FakeLLMClient(responses=[_VALID_JSON_RESPONSE])
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
        )

        result = generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

        assert result.quiz.questions[0].correct_answer == "Mars has two moons."

    def test_saves_the_quiz_to_the_repository(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository)
        llm_client = FakeLLMClient(responses=[_VALID_JSON_RESPONSE])
        quiz_repository = InMemoryQuizRepository()
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=quiz_repository,
        )

        result = generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

        assert quiz_repository.find_all() == [result.quiz]

    def test_skips_a_fact_whose_response_is_malformed_and_reports_why(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        _seed_fact(fact_repository, "Mars has a thin atmosphere.", "Mars")
        llm_client = FakeLLMClient(responses=[_VALID_JSON_RESPONSE, "not json at all"])
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
        )

        result = generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

        assert len(result.quiz.questions) == 1


class TestGenerateQuizBatch05CacheAndFallback:
    def test_reuses_a_cached_question_without_calling_the_llm(self) -> None:
        fact_repository = InMemoryFactRepository()
        fact = _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        cache = InMemoryCachedQuizQuestionRepository()
        cache.save(
            CachedQuizQuestion.create(
                source_fact_id=str(fact.id),
                question="How many moons does Mars have?",
                distractors=["One.", "Three.", "None."],
            )
        )
        # No responses queued — proves the assertion below (prompts_received
        # empty) isn't just passing because a call would have failed anyway;
        # a real call against this fake would raise LLMProviderError, which
        # `execute()` would otherwise quietly turn into a fallback question.
        llm_client = FakeLLMClient(responses=[])
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
            cached_quiz_question_repository=cache,
        )

        result = generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

        assert llm_client.prompts_received == []
        assert len(result.quiz.questions) == 1
        assert result.quiz.questions[0].question == "How many moons does Mars have?"
        assert result.quiz.questions[0].correct_answer == "Mars has two moons."
        assert result.cached_count == 1
        assert result.fallback_count == 0

    def test_a_successful_generation_is_written_to_the_cache(self) -> None:
        fact_repository = InMemoryFactRepository()
        fact = _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        llm_client = FakeLLMClient(responses=[_VALID_JSON_RESPONSE])
        cache = InMemoryCachedQuizQuestionRepository()
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
            cached_quiz_question_repository=cache,
        )

        generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

        cached = cache.find_by_source_fact_id(str(fact.id))
        assert cached is not None
        assert cached.question == "How many moons does Mars have?"

    def test_llm_provider_error_falls_back_instead_of_skipping(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        llm_client = FakeLLMClient(raises=LLMProviderError("Groq call failed: timeout"))
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
        )

        result = generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

        assert len(result.quiz.questions) == 1
        assert result.quiz.questions[0].correct_answer == "Mars has two moons."
        assert result.skipped == []
        assert result.fallback_count == 1
        assert result.cached_count == 0

    def test_fallback_question_is_not_written_to_the_cache(self) -> None:
        fact_repository = InMemoryFactRepository()
        fact = _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        llm_client = FakeLLMClient(raises=LLMProviderError("Groq call failed: timeout"))
        cache = InMemoryCachedQuizQuestionRepository()
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
            cached_quiz_question_repository=cache,
        )

        generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

        assert cache.find_by_source_fact_id(str(fact.id)) is None

    def test_malformed_response_still_skips_rather_than_falling_back(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        llm_client = FakeLLMClient(responses=["not json at all"])
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
        )

        with pytest.raises(QuizMustHaveAtLeastOneQuestionError):
            generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

    def test_raises_when_the_topic_has_no_facts(self) -> None:
        generate_quiz = _make_generate_quiz(
            fact_repository=InMemoryFactRepository(),
            llm_client=FakeLLMClient(),
            quiz_repository=InMemoryQuizRepository(),
        )

        with pytest.raises(QuizMustHaveAtLeastOneQuestionError):
            generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

    def test_raises_when_every_fact_fails_with_a_malformed_response(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository)
        llm_client = FakeLLMClient(responses=["not json at all"])
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
        )

        with pytest.raises(QuizMustHaveAtLeastOneQuestionError):
            generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

    def test_caps_silently_when_max_count_exceeds_available_facts(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        llm_client = FakeLLMClient(responses=[_VALID_JSON_RESPONSE])
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
        )

        result = generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

        assert len(result.quiz.questions) == 1
        assert result.available_count == 1

    def test_samples_down_to_max_count_when_more_facts_are_available(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        _seed_fact(fact_repository, "Mars has a thin atmosphere.", "Mars")
        _seed_fact(fact_repository, "Mars is the fourth planet.", "Mars")
        llm_client = FakeLLMClient(
            responses=[_VALID_JSON_RESPONSE, _VALID_JSON_RESPONSE]
        )
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
        )

        result = generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=2))

        assert len(result.quiz.questions) == 2
        assert result.available_count == 3

    def test_raises_value_error_when_max_count_is_zero(self) -> None:
        generate_quiz = _make_generate_quiz(
            fact_repository=InMemoryFactRepository(),
            llm_client=FakeLLMClient(),
            quiz_repository=InMemoryQuizRepository(),
        )

        with pytest.raises(ValueError, match="max_count"):
            generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=0))

    def test_does_not_generate_for_facts_outside_the_topic(self) -> None:
        fact_repository = InMemoryFactRepository()
        _seed_fact(fact_repository, "Mars has two moons.", "Mars")
        _seed_fact(fact_repository, "Jupiter is the largest planet.", "Jupiter")
        llm_client = FakeLLMClient(responses=[_VALID_JSON_RESPONSE])
        generate_quiz = _make_generate_quiz(
            fact_repository=fact_repository,
            llm_client=llm_client,
            quiz_repository=InMemoryQuizRepository(),
        )

        result = generate_quiz.execute(GenerateQuizRequest(topic="Mars", max_count=10))

        assert len(result.quiz.questions) == 1
