"""GenerateFlashcardFront Use Case — apps/ai_intelligence's Application
layer.

Batch-02: the simpler of this batch's two capabilities. Given a Fact's
content, phrase it as a short question whose answer *is* that Fact —
e.g. "Mars has two moons: Phobos and Deimos." -> "How many moons does
Mars have?".

Deliberately takes raw strings (`fact_content`, `topic`), not a
`domains.knowledge.src.aggregates.Fact` — this domain has no dependency
on Knowledge's domain layer, and shouldn't need one just to build a
prompt string. Whatever future Assessment use case orchestrates "get
Facts from Knowledge, generate a question for each" (Domain
Interactions.md, Example 4) is the one place that talks to both
domains; this use case only needs text.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.ai_intelligence.src.exceptions import MalformedLLMResponseError
from domains.ai_intelligence.src.ports import LLMClient


@dataclass(frozen=True, slots=True)
class GenerateFlashcardFrontRequest:
    """Input for the Generate Flashcard Front use case."""

    fact_content: str
    topic: str


@dataclass(frozen=True, slots=True)
class GenerateFlashcardFrontResult:
    """Output for the Generate Flashcard Front use case.

    `back` is the caller's own `fact_content`, echoed straight through —
    never derived from the LLM. Same "scored against the Fact's
    known-correct content, no LLM involved in scoring, ever" guarantee
    Domain Interactions.md's Example 4 describes: the LLM's only job
    here is phrasing the question, not deciding what the correct answer
    is.
    """

    front: str
    back: str


def _build_prompt(*, fact_content: str, topic: str) -> str:
    """Build the flashcard-front prompt.

    Tightened same day as first written (Prashant): a real Groq call
    came back with a *statement* re-describing the fact instead of a
    genuine question — technically non-empty text, so it passed
    `execute()`'s only check at the time, but useless as a flashcard
    front. The instruction now explicitly demands a question mark and
    gives one concrete example, rather than trusting "write a question"
    alone to produce one. Still deliberately simple otherwise — no
    few-shot beyond the one example, no separate system prompt, same
    "crude on purpose" scope as this domain's LLM clients (Batch-01).
    """
    return (
        f"You are helping build astronomy flashcards. Given this true "
        f'fact about the topic "{topic}":\n\n'
        f'"{fact_content}"\n\n'
        f"Write one short question whose answer is exactly this fact. "
        f"It must be phrased as a genuine question ending in a question "
        f'mark — for example, "How many moons does Mars have?" — not a '
        f"restatement of the fact as a sentence. "
        f"Respond with only the question, no other text."
    )


class GenerateFlashcardFront:
    """Orchestrates Generate Flashcard Front — start to finish.

    Build a prompt, call the LLM, validate the shape of what came back,
    wrap it with the caller's own `fact_content` as `back`. The one
    check (`front.endswith("?")`) was added after a real Groq response
    came back as a plain statement instead of a question — everything
    else about the response stays unvalidated, since a flashcard front
    is otherwise free-form text with no other shape to violate.
    """

    def __init__(self, *, llm_client: LLMClient) -> None:
        """Initialize with the port this use case depends on."""
        self._llm_client = llm_client

    def execute(
        self, request: GenerateFlashcardFrontRequest
    ) -> GenerateFlashcardFrontResult:
        """Phrase a Fact's content as a flashcard-front question."""
        prompt = _build_prompt(fact_content=request.fact_content, topic=request.topic)
        front = self._llm_client.generate(prompt).strip()

        if not front.endswith("?"):
            raise MalformedLLMResponseError(
                f"Expected a question ending in '?', got: {front!r}"
            )

        return GenerateFlashcardFrontResult(front=front, back=request.fact_content)
