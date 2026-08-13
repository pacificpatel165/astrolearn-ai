"""GenerateFlashcards Use Case — apps/assessment's Application layer.

Assessment Batch-01's second capability, alongside `GenerateQuiz`.
Named plural (`GenerateFlashcards`, not `GenerateFlashcard`) even though
the batch's own title says "GenerateFlashcard" — this use case produces
one independent `Flashcard` aggregate *per Fact* in the topic (Batch-01's
confirmed design, see `Flashcard`'s own docstring), so a single call
naturally creates many aggregates, not one. `ImportFacts` (plural) over
`AddFact` (singular) is the same naming precedent for "one call, many
aggregates" in this codebase.

Same orchestration shape as `GenerateQuiz` — Knowledge's
`ListFactsByTopic` for the raw material, AI Intelligence's
`GenerateFlashcardFront` to phrase each Fact as a question — and the
same best-effort skip-on-failure handling. The one structural
difference: Flashcard has no "must have at least one" invariant the way
Quiz does (see `Quiz.create`'s docstring), so a topic where every Fact
fails generation simply returns an empty `flashcards` list alongside a
full `skipped` list, rather than raising.

Batch A (Prashant, 2026-08-13): `max_count` replaces Batch-01's
uncapped default, same "cap silently, sample randomly" design as
`GenerateQuiz`'s own Batch A change — see that module's docstring.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Literal

from apps.ai_intelligence.use_cases import (
    GenerateFlashcardFront,
    GenerateFlashcardFrontRequest,
)
from apps.knowledge.use_cases import ListFactsByTopic, ListFactsByTopicRequest
from domains.ai_intelligence.src.exceptions import (
    LLMProviderError,
    MalformedLLMResponseError,
)
from domains.assessment.src.aggregates import Flashcard
from domains.assessment.src.repositories import FlashcardRepository

SkipReason = Literal["llm_provider_error", "malformed_response"]


@dataclass(frozen=True, slots=True)
class GenerateFlashcardsRequest:
    """Input for the Generate Flashcards use case.

    Attributes:
        topic: The topic to generate flashcards for.
        max_count: The most flashcards to generate. If the topic has
            fewer Facts than this, every available Fact is used (no
            error) — see `execute()`'s own docstring.
    """

    topic: str
    max_count: int


@dataclass(frozen=True, slots=True)
class SkippedFlashcardFact:
    """One Fact that couldn't be turned into a flashcard, and why.

    Same shape as `GenerateQuiz`'s own `SkippedQuizFact`.
    """

    fact_id: str
    content: str
    reason: SkipReason


@dataclass(frozen=True, slots=True)
class GenerateFlashcardsResult:
    """Output for the Generate Flashcards use case.

    Attributes:
        flashcards: The generated Flashcards.
        skipped: Facts that couldn't be turned into a flashcard.
        available_count: How many Facts the topic actually had, before
            sampling down to `max_count`.
    """

    flashcards: list[Flashcard]
    skipped: list[SkippedFlashcardFact]
    available_count: int


class GenerateFlashcards:
    """Orchestrates Generate Flashcards — start to finish."""

    def __init__(
        self,
        *,
        list_facts_by_topic: ListFactsByTopic,
        generate_flashcard_front: GenerateFlashcardFront,
        repository: FlashcardRepository,
    ) -> None:
        """Initialize with the use cases and port this use case depends on."""
        self._list_facts_by_topic = list_facts_by_topic
        self._generate_flashcard_front = generate_flashcard_front
        self._repository = repository

    def execute(self, request: GenerateFlashcardsRequest) -> GenerateFlashcardsResult:
        """Generate at most `max_count` Flashcards from a topic's Facts.

        Over-requesting caps silently to whatever the topic has;
        under-requesting takes a random sample — same rules as
        `GenerateQuiz.execute()`. Unlike `GenerateQuiz`, a topic with no
        Facts, or where every Fact fails generation, is not an error
        here — it simply returns an empty `flashcards` list; see this
        module's own docstring for why Flashcard has no "at least one"
        invariant to violate.

        Raises:
            ValueError: If `max_count` is less than 1.
        """
        if request.max_count < 1:
            raise ValueError("max_count must be at least 1.")

        facts = self._list_facts_by_topic.execute(
            ListFactsByTopicRequest(topic=request.topic)
        ).facts
        available_count = len(facts)

        if available_count > request.max_count:
            facts = random.sample(facts, request.max_count)

        flashcards: list[Flashcard] = []
        skipped: list[SkippedFlashcardFact] = []

        for fact in facts:
            try:
                result = self._generate_flashcard_front.execute(
                    GenerateFlashcardFrontRequest(
                        fact_content=fact.content.value,
                        topic=fact.topic.value,
                    )
                )
            except LLMProviderError:
                skipped.append(
                    SkippedFlashcardFact(
                        fact_id=str(fact.id),
                        content=fact.content.value,
                        reason="llm_provider_error",
                    )
                )
                continue
            except MalformedLLMResponseError:
                skipped.append(
                    SkippedFlashcardFact(
                        fact_id=str(fact.id),
                        content=fact.content.value,
                        reason="malformed_response",
                    )
                )
                continue

            flashcard = Flashcard.create(
                topic=fact.topic.value,
                front=result.front,
                back=result.back,
                source_fact_id=str(fact.id),
            )

            self._repository.save(flashcard)

            flashcards.append(flashcard)

        return GenerateFlashcardsResult(
            flashcards=flashcards, skipped=skipped, available_count=available_count
        )
