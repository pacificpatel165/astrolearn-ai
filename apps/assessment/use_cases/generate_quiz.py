"""GenerateQuiz Use Case — apps/assessment's Application layer.

Assessment Batch-01: the Assessment Domain's first use case, and the
first use case in this codebase that orchestrates two other domains at
once — Knowledge (`ListFactsByTopic`, to get the raw material) and AI
Intelligence (`GenerateQuizQuestion`, to phrase each Fact as a
question) — exactly the flow
docs/architecture/domains/Domain Interactions.md's Example 4 describes.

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

Batch-05 (ADR-011 points 1-2), design confirmed with Prashant
2026-08-14: per Fact, in order —

1. **Cache check.** If `CachedQuizQuestionRepository.find_by_source_fact_id`
   already has an entry for this Fact, reuse it directly — no LLM call.
2. **Real generation.** On a cache miss, call `GenerateQuizQuestion` as
   before. On success, the result is both used *and* written to the
   cache, so the next quiz covering this Fact gets a cache hit.
3. **No-LLM fallback**, only on `LLMProviderError` (unavailable/quota)
   and only after a cache miss — `MalformedLLMResponseError` still
   skips the Fact unchanged, since a fallback template wouldn't fix a
   real parsing bug, it would just hide one. The fallback keeps
   `QuizQuestion`'s existing 4-option shape (`correct_answer` stays
   `fact.content`, the invariant is not touched) but with generic,
   deliberately-not-plausible distractors, since there is no LLM
   available to invent believable wrong answers. Fallback questions are
   **never** written to the cache — see `CachedQuizQuestion`'s own
   docstring for why a quota outage must not permanently pollute future
   quizzes with a placeholder question.

`GenerateQuizResult` gains `cached_count`/`fallback_count` so a caller
can tell "a real LLM call happened" apart from "this was reused" or
"this was a degraded template" — the same caller-visibility reasoning
`available_count` (Batch A) already established.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Final, Literal

from apps.ai_intelligence.use_cases import (
    GenerateQuizQuestion,
    GenerateQuizQuestionRequest,
)
from apps.knowledge.use_cases import ListFactsByTopic, ListFactsByTopicRequest
from domains.ai_intelligence.src.exceptions import (
    LLMProviderError,
    MalformedLLMResponseError,
)
from domains.assessment.src.aggregates import CachedQuizQuestion, Quiz
from domains.assessment.src.entities import QuizQuestion
from domains.assessment.src.repositories import (
    CachedQuizQuestionRepository,
    QuizRepository,
)

#: Batch-05 note: `"llm_provider_error"` was removed as a possible
#: value — that case now produces a fallback question (see
#: `_FALLBACK_DISTRACTORS`) instead of a skip. `malformed_response` is
#: the only reason left, kept as a `Literal` (not a bare `str`) so a
#: future new skip reason is still a deliberate, typed addition.
SkipReason = Literal["malformed_response"]

# Deliberately generic and not fact-specific — a no-LLM fallback has no
# way to invent a plausible-but-wrong answer (that's the one thing the
# LLM call was for). See this module's own docstring for why the
# fallback's `correct_answer` still stays `fact.content`, invariant
# intact.
_FALLBACK_DISTRACTORS: Final = [
    "This is a common misconception, not the correct fact.",
    "There is no reliable data supporting this statement.",
    "This does not accurately describe the topic.",
]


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
    what was skipped, not just a smaller-than-expected quiz. As of
    Batch-05, the only way a Fact ends up here is a malformed LLM
    response — an `LLMProviderError` no longer skips the Fact, it
    produces a fallback question instead (see this module's own
    docstring).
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
        cached_count: How many questions were reused from the cache
            (Batch-05) instead of calling the LLM.
        fallback_count: How many questions used the no-LLM template
            fallback (Batch-05) because the LLM was unavailable.
    """

    quiz: Quiz
    skipped: list[SkippedQuizFact]
    available_count: int
    cached_count: int
    fallback_count: int


class GenerateQuiz:
    """Orchestrates Generate Quiz — start to finish.

    Depends on two other domains' use cases (constructor-injected, like
    every port in this codebase) plus this domain's own `QuizRepository`
    and, since Batch-05, `CachedQuizQuestionRepository` — never on
    `infrastructure/` or on `apps.knowledge`'s / `apps.ai_intelligence`'s
    own repositories/LLM clients directly.
    """

    def __init__(
        self,
        *,
        list_facts_by_topic: ListFactsByTopic,
        generate_quiz_question: GenerateQuizQuestion,
        repository: QuizRepository,
        cached_quiz_question_repository: CachedQuizQuestionRepository,
    ) -> None:
        """Initialize with the use cases and ports this use case depends on."""
        self._list_facts_by_topic = list_facts_by_topic
        self._generate_quiz_question = generate_quiz_question
        self._repository = repository
        self._cached_quiz_question_repository = cached_quiz_question_repository

    def execute(self, request: GenerateQuizRequest) -> GenerateQuizResult:
        """Generate a Quiz of at most `max_count` questions from a topic.

        Over-requesting caps silently to whatever the topic has (Prashant,
        2026-08-13) — no error, `available_count` on the result tells the
        caller how many actually existed. Under-requesting takes a random
        sample of the topic's Facts, not the first `max_count` — so
        generating twice on the same topic doesn't always produce the
        same subset.

        Per Fact (Batch-05, ADR-011 points 1-2): check the cache first;
        on a miss, call the LLM and cache a real success; on
        `LLMProviderError` with no cache hit, fall back to a templated
        question instead of skipping — see this module's own docstring
        for the full sequencing and why `MalformedLLMResponseError`
        still skips unchanged.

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
        cached_count = 0
        fallback_count = 0

        for fact in facts:
            source_fact_id = str(fact.id)
            cached = self._cached_quiz_question_repository.find_by_source_fact_id(
                source_fact_id
            )

            if cached is not None:
                questions.append(
                    QuizQuestion.create(
                        question=cached.question,
                        correct_answer=fact.content.value,
                        distractors=cached.distractors,
                        source_fact_id=source_fact_id,
                    )
                )
                cached_count += 1
                continue

            try:
                result = self._generate_quiz_question.execute(
                    GenerateQuizQuestionRequest(
                        fact_content=fact.content.value,
                        topic=fact.topic.value,
                    )
                )
            except LLMProviderError:
                questions.append(
                    QuizQuestion.create(
                        question=(
                            f"Which of the following is true about {fact.topic.value}?"
                        ),
                        correct_answer=fact.content.value,
                        distractors=list(_FALLBACK_DISTRACTORS),
                        source_fact_id=source_fact_id,
                    )
                )
                fallback_count += 1
                continue
            except MalformedLLMResponseError:
                skipped.append(
                    SkippedQuizFact(
                        fact_id=source_fact_id,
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
                    source_fact_id=source_fact_id,
                )
            )
            self._cached_quiz_question_repository.save(
                CachedQuizQuestion.create(
                    source_fact_id=source_fact_id,
                    question=result.question,
                    distractors=result.distractors,
                )
            )

        quiz = Quiz.create(topic=request.topic, questions=questions)

        self._repository.save(quiz)

        return GenerateQuizResult(
            quiz=quiz,
            skipped=skipped,
            available_count=available_count,
            cached_count=cached_count,
            fallback_count=fallback_count,
        )
