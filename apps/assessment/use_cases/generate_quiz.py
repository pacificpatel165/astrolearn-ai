"""GenerateQuiz Use Case — apps/assessment's Application layer.

Assessment Batch-01: the Assessment Domain's first use case, and the
first use case in this codebase that orchestrates two other domains at
once — Knowledge (`ListFactsByTopic`, to get the raw material) and AI
Intelligence (`GenerateQuizQuestion`, to phrase each Fact as a
question) — exactly the flow
docs/architecture/domains/Domain Interactions.md's Example 4 describes,
minus that example's cache-check and no-LLM templated-fallback steps
(ADR-011 points 1-2), which are explicitly deferred to a future
"Assessment Batch-05: cache generated questions + no-LLM fallback"
batch, not part of this first slice.

Best-effort, not fail-fast (Prashant, 2026-08-13): if AI Intelligence
can't generate a question for one particular Fact (a malformed LLM
response, a provider error), that Fact is skipped and reported, not
allowed to abort the whole quiz — same "one bad entry shouldn't block
the rest" reasoning `ImportFacts` already established for Knowledge's
own bulk operation.

Batch A (Prashant, 2026-08-13): `max_count` replaces Batch-01's
uncapped "one question per Fact" default — a student now chooses how
many questions they want before generating. Confirmed design: over-
requesting (more than the topic has Facts) silently caps to what's
available rather than erroring, and under-requesting takes a random
sample of the topic's Facts (not the first N) so repeated generation
on the same topic doesn't always surface the same subset.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Literal

from apps.ai_intelligence.use_cases import (
    GenerateQuizQuestion,
    GenerateQuizQuestionRequest,
)
from apps.knowledge.use_cases import ListFactsByTopic, ListFactsByTopicRequest
from domains.ai_intelligence.src.exceptions import (
    LLMProviderError,
    MalformedLLMResponseError,
)
from domains.assessment.src.aggregates import Quiz
from domains.assessment.src.entities import QuizQuestion
from domains.assessment.src.repositories import QuizRepository

SkipReason = Literal["llm_provider_error", "malformed_response"]


@dataclass(frozen=True, slots=True)
class GenerateQuizRequest:
    """Input for the Generate Quiz use case.

    Attributes:
        topic: The topic to generate questions for.
        max_count: The most questions to generate. If the topic has
            fewer Facts than this, every available Fact is used (no
            error) — see `execute()`'s own docstring.
    """

    topic: str
    max_count: int


@dataclass(frozen=True, slots=True)
class SkippedQuizFact:
    """One Fact that couldn't be turned into a quiz question, and why.

    Same shape and reasoning as `ImportFacts`'s own `SkippedFactEntry` —
    the caller (an Admin/learner-facing GUI, eventually) needs to see
    what was skipped, not just a smaller-than-expected quiz.
    `llm_provider_error` vs. `malformed_response` are kept as distinct
    reasons here for the same reason AI Intelligence keeps
    `LLMProviderError`/`MalformedLLMResponseError` as two separate
    exception types — a future retry policy might treat "the call
    failed" differently from "the call succeeded but came back unusable".
    """

    fact_id: str
    content: str
    reason: SkipReason


@dataclass(frozen=True, slots=True)
class GenerateQuizResult:
    """Output for the Generate Quiz use case.

    Attributes:
        quiz: The generated Quiz.
        skipped: Facts that couldn't be turned into a question.
        available_count: How many Facts the topic actually had, before
            sampling down to `max_count` — lets the caller tell a
            student "you asked for 10, only 6 exist for this topic."
    """

    quiz: Quiz
    skipped: list[SkippedQuizFact]
    available_count: int


class GenerateQuiz:
    """Orchestrates Generate Quiz — start to finish.

    Depends on two other domains' use cases (constructor-injected, like
    every port in this codebase) plus this domain's own `QuizRepository`
    — never on `infrastructure/` or on `apps.knowledge`'s /
    `apps.ai_intelligence`'s own repositories/LLM clients directly.
    """

    def __init__(
        self,
        *,
        list_facts_by_topic: ListFactsByTopic,
        generate_quiz_question: GenerateQuizQuestion,
        repository: QuizRepository,
    ) -> None:
        """Initialize with the use cases and port this use case depends on."""
        self._list_facts_by_topic = list_facts_by_topic
        self._generate_quiz_question = generate_quiz_question
        self._repository = repository

    def execute(self, request: GenerateQuizRequest) -> GenerateQuizResult:
        """Generate a Quiz of at most `max_count` questions from a topic.

        Over-requesting caps silently to whatever the topic has (Prashant,
        2026-08-13) — no error, `available_count` on the result tells the
        caller how many actually existed. Under-requesting takes a random
        sample of the topic's Facts, not the first `max_count` — so
        generating twice on the same topic doesn't always produce the
        same subset.

        Raises:
            ValueError: If `max_count` is less than 1.
            QuizMustHaveAtLeastOneQuestionError: If the topic has no
                Facts, or generation failed for every Fact it has —
                deliberately not caught here and turned into an empty
                Quiz; a Quiz is meaningless with zero questions (see
                `Quiz.create`'s own docstring), so this is a real error
                for the caller to handle, not a silent empty result.
        """
        if request.max_count < 1:
            raise ValueError("max_count must be at least 1.")

        facts = self._list_facts_by_topic.execute(
            ListFactsByTopicRequest(topic=request.topic)
        ).facts
        available_count = len(facts)

        if available_count > request.max_count:
            facts = random.sample(facts, request.max_count)

        questions: list[QuizQuestion] = []
        skipped: list[SkippedQuizFact] = []

        for fact in facts:
            try:
                result = self._generate_quiz_question.execute(
                    GenerateQuizQuestionRequest(
                        fact_content=fact.content.value,
                        topic=fact.topic.value,
                    )
                )
            except LLMProviderError:
                skipped.append(
                    SkippedQuizFact(
                        fact_id=str(fact.id),
                        content=fact.content.value,
                        reason="llm_provider_error",
                    )
                )
                continue
            except MalformedLLMResponseError:
                skipped.append(
                    SkippedQuizFact(
                        fact_id=str(fact.id),
                        content=fact.content.value,
                        reason="malformed_response",
                    )
                )
                continue

            questions.append(
                QuizQuestion.create(
                    question=result.question,
                    correct_answer=result.correct_answer,
                    distractors=result.distractors,
                    source_fact_id=str(fact.id),
                )
            )

        quiz = Quiz.create(topic=request.topic, questions=questions)

        self._repository.save(quiz)

        return GenerateQuizResult(
            quiz=quiz, skipped=skipped, available_count=available_count
        )
