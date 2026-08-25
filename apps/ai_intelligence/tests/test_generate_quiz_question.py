"""End-to-end test for the GenerateQuizQuestion use case."""

from __future__ import annotations

import pytest

from apps.ai_intelligence.use_cases import (
    GenerateQuizQuestion,
    GenerateQuizQuestionRequest,
)
from domains.ai_intelligence.src.exceptions import (
    LLMProviderError,
    MalformedLLMResponseError,
)
from domains.ai_intelligence.tests.fakes.fake_llm_client import FakeLLMClient

_FACT_CONTENT = "Mars has two moons: Phobos and Deimos."
_VALID_JSON_RESPONSE = (
    '{"question": "How many moons does Mars have?", '
    '"distractors": ["One moon.", "Three moons.", "No moons."]}'
)


class TestGenerateQuizQuestion:
    def test_returns_the_parsed_question_and_distractors(self) -> None:
        llm_client = FakeLLMClient(responses=[_VALID_JSON_RESPONSE])
        generate = GenerateQuizQuestion(llm_client=llm_client)

        result = generate.execute(
            GenerateQuizQuestionRequest(fact_content=_FACT_CONTENT, topic="Mars")
        )

        assert result.question == "How many moons does Mars have?"
        assert result.distractors == ["One moon.", "Three moons.", "No moons."]

    def test_correct_answer_is_always_the_callers_fact_content(self) -> None:
        llm_client = FakeLLMClient(responses=[_VALID_JSON_RESPONSE])
        generate = GenerateQuizQuestion(llm_client=llm_client)

        result = generate.execute(
            GenerateQuizQuestionRequest(fact_content=_FACT_CONTENT, topic="Mars")
        )

        assert result.correct_answer == _FACT_CONTENT

    def test_parses_response_wrapped_in_a_markdown_code_fence(self) -> None:
        fenced = f"```json\n{_VALID_JSON_RESPONSE}\n```"
        llm_client = FakeLLMClient(responses=[fenced])
        generate = GenerateQuizQuestion(llm_client=llm_client)

        result = generate.execute(
            GenerateQuizQuestionRequest(fact_content=_FACT_CONTENT, topic="Mars")
        )

        assert result.question == "How many moons does Mars have?"

    def test_raises_malformed_response_on_invalid_json(self) -> None:
        llm_client = FakeLLMClient(responses=["not json at all"])
        generate = GenerateQuizQuestion(llm_client=llm_client)

        with pytest.raises(MalformedLLMResponseError):
            generate.execute(
                GenerateQuizQuestionRequest(fact_content=_FACT_CONTENT, topic="Mars")
            )

    def test_raises_malformed_response_when_question_is_missing(self) -> None:
        llm_client = FakeLLMClient(
            responses=['{"distractors": ["One.", "Two.", "Three."]}']
        )
        generate = GenerateQuizQuestion(llm_client=llm_client)

        with pytest.raises(MalformedLLMResponseError):
            generate.execute(
                GenerateQuizQuestionRequest(fact_content=_FACT_CONTENT, topic="Mars")
            )

    def test_raises_malformed_response_when_question_is_not_phrased_as_one(
        self,
    ) -> None:
        llm_client = FakeLLMClient(
            responses=[
                (
                    '{"question": "Mars has two moons.", '
                    '"distractors": ["One.", "Three.", "None."]}'
                )
            ]
        )
        generate = GenerateQuizQuestion(llm_client=llm_client)

        with pytest.raises(MalformedLLMResponseError):
            generate.execute(
                GenerateQuizQuestionRequest(fact_content=_FACT_CONTENT, topic="Mars")
            )

    def test_raises_malformed_response_when_distractor_count_is_wrong(self) -> None:
        llm_client = FakeLLMClient(
            responses=['{"question": "Q?", "distractors": ["Only one."]}']
        )
        generate = GenerateQuizQuestion(llm_client=llm_client)

        with pytest.raises(MalformedLLMResponseError):
            generate.execute(
                GenerateQuizQuestionRequest(fact_content=_FACT_CONTENT, topic="Mars")
            )

    def test_raises_malformed_response_when_a_distractor_is_empty(self) -> None:
        llm_client = FakeLLMClient(
            responses=['{"question": "Q?", "distractors": ["One.", "", "Three."]}']
        )
        generate = GenerateQuizQuestion(llm_client=llm_client)

        with pytest.raises(MalformedLLMResponseError):
            generate.execute(
                GenerateQuizQuestionRequest(fact_content=_FACT_CONTENT, topic="Mars")
            )

    def test_propagates_llm_provider_error(self) -> None:
        llm_client = FakeLLMClient(raises=LLMProviderError("Groq call failed: timeout"))
        generate = GenerateQuizQuestion(llm_client=llm_client)

        with pytest.raises(LLMProviderError):
            generate.execute(
                GenerateQuizQuestionRequest(fact_content=_FACT_CONTENT, topic="Mars")
            )
