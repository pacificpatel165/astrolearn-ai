"""End-to-end test for the GenerateText use case."""

from __future__ import annotations

import pytest

from apps.ai_intelligence.use_cases import GenerateText, GenerateTextRequest
from domains.ai_intelligence.src.exceptions import LLMProviderError
from domains.ai_intelligence.tests.fakes.fake_llm_client import FakeLLMClient


class TestGenerateText:
    def test_returns_the_llm_clients_response(self) -> None:
        llm_client = FakeLLMClient(responses=["Mars has two moons."])
        generate_text = GenerateText(llm_client=llm_client)

        result = generate_text.execute(
            GenerateTextRequest(prompt="Tell me about Mars.")
        )

        assert result.text == "Mars has two moons."

    def test_passes_the_prompt_through_unchanged(self) -> None:
        llm_client = FakeLLMClient(responses=["An answer."])
        generate_text = GenerateText(llm_client=llm_client)

        generate_text.execute(GenerateTextRequest(prompt="Tell me about Mars."))

        assert llm_client.prompts_received == ["Tell me about Mars."]

    def test_propagates_llm_provider_error(self) -> None:
        llm_client = FakeLLMClient(raises=LLMProviderError("Groq call failed: timeout"))
        generate_text = GenerateText(llm_client=llm_client)

        with pytest.raises(LLMProviderError):
            generate_text.execute(GenerateTextRequest(prompt="Tell me about Mars."))
