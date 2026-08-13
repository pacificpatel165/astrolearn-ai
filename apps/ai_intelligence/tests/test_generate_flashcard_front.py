"""End-to-end test for the GenerateFlashcardFront use case."""

from __future__ import annotations

import pytest

from apps.ai_intelligence.use_cases import (
    GenerateFlashcardFront,
    GenerateFlashcardFrontRequest,
)
from domains.ai_intelligence.src.exceptions import (
    LLMProviderError,
    MalformedLLMResponseError,
)
from domains.ai_intelligence.tests.fakes.fake_llm_client import FakeLLMClient


class TestGenerateFlashcardFront:
    def test_returns_the_llms_phrasing_as_front(self) -> None:
        llm_client = FakeLLMClient(responses=["How many moons does Mars have?"])
        generate = GenerateFlashcardFront(llm_client=llm_client)

        result = generate.execute(
            GenerateFlashcardFrontRequest(
                fact_content="Mars has two moons: Phobos and Deimos.",
                topic="Mars",
            )
        )

        assert result.front == "How many moons does Mars have?"

    def test_back_is_always_the_callers_fact_content_verbatim(self) -> None:
        llm_client = FakeLLMClient(responses=["Some question the LLM invented?"])
        generate = GenerateFlashcardFront(llm_client=llm_client)

        result = generate.execute(
            GenerateFlashcardFrontRequest(
                fact_content="Mars has two moons: Phobos and Deimos.",
                topic="Mars",
            )
        )

        assert result.back == "Mars has two moons: Phobos and Deimos."

    def test_prompt_includes_the_fact_content_and_topic(self) -> None:
        llm_client = FakeLLMClient(responses=["A question?"])
        generate = GenerateFlashcardFront(llm_client=llm_client)

        generate.execute(
            GenerateFlashcardFrontRequest(
                fact_content="Mars has two moons: Phobos and Deimos.",
                topic="Mars",
            )
        )

        prompt = llm_client.prompts_received[0]
        assert "Mars has two moons: Phobos and Deimos." in prompt
        assert "Mars" in prompt

    def test_strips_whitespace_from_the_llms_response(self) -> None:
        llm_client = FakeLLMClient(responses=["  How many moons does Mars have?  \n"])
        generate = GenerateFlashcardFront(llm_client=llm_client)

        result = generate.execute(
            GenerateFlashcardFrontRequest(
                fact_content="Mars has two moons.", topic="Mars"
            )
        )

        assert result.front == "How many moons does Mars have?"

    def test_raises_malformed_response_when_not_phrased_as_a_question(self) -> None:
        llm_client = FakeLLMClient(responses=["Mars has two moons."])
        generate = GenerateFlashcardFront(llm_client=llm_client)

        with pytest.raises(MalformedLLMResponseError):
            generate.execute(
                GenerateFlashcardFrontRequest(
                    fact_content="Mars has two moons.", topic="Mars"
                )
            )

    def test_propagates_llm_provider_error(self) -> None:
        llm_client = FakeLLMClient(raises=LLMProviderError("Groq call failed: timeout"))
        generate = GenerateFlashcardFront(llm_client=llm_client)

        with pytest.raises(LLMProviderError):
            generate.execute(
                GenerateFlashcardFrontRequest(
                    fact_content="Mars has two moons.", topic="Mars"
                )
            )
