"""GenerateQuizQuestion Use Case — apps/ai_intelligence's Application
layer.

Batch-02's second capability, alongside `GenerateFlashcardFront`. Given
a Fact's content, produce a multiple-choice question: the question
text, plus exactly three plausible-but-wrong distractor answers. The
correct answer is always the caller's own `fact_content`, echoed
through unchanged — same "no LLM involved in scoring, ever" guarantee
`GenerateFlashcardFront`'s own docstring describes; only the distractors
are free-form LLM output, since only they need to be invented.

A real step up in complexity from `GenerateFlashcardFront`: the LLM is
asked for structured (JSON) output here, not a single sentence, so this
use case also has to defensively parse and validate what comes back —
`GenerateFlashcardFront` has nothing equivalent to validate.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from domains.ai_intelligence.src.exceptions import MalformedLLMResponseError
from domains.ai_intelligence.src.ports import LLMClient

_DISTRACTOR_COUNT = 3

# Matches an LLM response wrapped in a markdown code fence (```json ...
# ``` or plain ``` ... ```) — models asked for "only JSON" still
# sometimes wrap it in one anyway. Stripped before `json.loads`, not
# worked around by asking the prompt more insistently — a parsing-side
# fix is deterministic; a prompt-side one is not.
_CODE_FENCE_PATTERN = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class GenerateQuizQuestionRequest:
    """Input for the Generate Quiz Question use case."""

    fact_content: str
    topic: str


@dataclass(frozen=True, slots=True)
class GenerateQuizQuestionResult:
    """Output for the Generate Quiz Question use case.

    `correct_answer` is the caller's own `fact_content`, never the
    LLM's — see this module's own docstring for why. `distractors` is
    always exactly `_DISTRACTOR_COUNT` (3) plausible-but-wrong options;
    `execute()` raises rather than returning a short/malformed list.
    """

    question: str
    correct_answer: str
    distractors: list[str]


def _build_prompt(*, fact_content: str, topic: str) -> str:
    """Build the quiz-question prompt.

    Asks for a strict JSON shape and nothing else — deliberately
    over-specified ("respond with ONLY valid JSON, no other text, no
    markdown") since the whole point is a response `_parse_response`
    can parse without guessing. Same "crude on purpose" scope as this
    domain's LLM clients (Batch-01) — no few-shot examples beyond the
    one below, no retry if the model doesn't comply the first time.

    Tightened same day as first written (Prashant): a real Groq call
    returned a `question` field that was a restated statement, not an
    actual question — valid JSON, so it parsed fine, just not usable.
    The instruction now explicitly demands a question mark and shows
    one concrete example in the requested JSON shape itself, rather
    than trusting "write a quiz question" alone to produce one.
    """
    return (
        f"You are writing an astronomy multiple-choice quiz question. "
        f'Given this true fact about the topic "{topic}":\n\n'
        f'"{fact_content}"\n\n'
        f"Write one quiz question whose correct answer is exactly this "
        f"fact, plus exactly {_DISTRACTOR_COUNT} plausible but "
        f"incorrect distractor answers (each a similar length/shape to "
        f"the fact, not obviously wrong). The question must be phrased "
        f"as a genuine question ending in a question mark, not a "
        f"restatement of the fact as a sentence.\n\n"
        f"Respond with ONLY valid JSON in exactly this shape, no other "
        f"text, no markdown code fences — for example:\n"
        f'{{"question": "How many moons does Mars have?", '
        f'"distractors": ["One moon.", "Three moons.", "No moons."]}}'
    )


def _parse_response(text: str) -> tuple[str, list[str]]:
    """Parse the LLM's response into (question, distractors).

    Raises:
        MalformedLLMResponseError: If the response isn't valid JSON, is
            missing either field, `question` isn't phrased as a real
            question (doesn't end in "?"), or `distractors` isn't a
            list of exactly `_DISTRACTOR_COUNT` non-empty strings.
    """
    stripped = _CODE_FENCE_PATTERN.sub("", text.strip()).strip()

    try:
        payload = json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise MalformedLLMResponseError(
            f"Expected valid JSON from the LLM, got: {text!r}"
        ) from exc

    if not isinstance(payload, dict):
        raise MalformedLLMResponseError(
            f"Expected a JSON object from the LLM, got: {text!r}"
        )

    question = payload.get("question")
    distractors = payload.get("distractors")

    if not isinstance(question, str) or not question.strip():
        raise MalformedLLMResponseError(
            f"Expected a non-empty 'question' string, got: {payload!r}"
        )

    if not question.strip().endswith("?"):
        raise MalformedLLMResponseError(
            f"Expected 'question' to be phrased as a real question ending "
            f"in '?', got: {payload!r}"
        )

    if (
        not isinstance(distractors, list)
        or len(distractors) != _DISTRACTOR_COUNT
        or not all(isinstance(item, str) and item.strip() for item in distractors)
    ):
        raise MalformedLLMResponseError(
            f"Expected exactly {_DISTRACTOR_COUNT} non-empty 'distractors' "
            f"strings, got: {payload!r}"
        )

    return question.strip(), [item.strip() for item in distractors]


class GenerateQuizQuestion:
    """Orchestrates Generate Quiz Question — start to finish."""

    def __init__(self, *, llm_client: LLMClient) -> None:
        """Initialize with the port this use case depends on."""
        self._llm_client = llm_client

    def execute(
        self, request: GenerateQuizQuestionRequest
    ) -> GenerateQuizQuestionResult:
        """Generate a multiple-choice question for a Fact."""
        prompt = _build_prompt(fact_content=request.fact_content, topic=request.topic)
        response_text = self._llm_client.generate(prompt)

        question, distractors = _parse_response(response_text)

        return GenerateQuizQuestionResult(
            question=question,
            correct_answer=request.fact_content,
            distractors=distractors,
        )
