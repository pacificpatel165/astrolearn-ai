"""Assessment (Quiz/Flashcard) HTTP endpoints — Batch-03.

Access decided the same way Knowledge Batch-03's own docstring decided
Facts' access: this is a learner-facing action (generating study
material to work through), not curation, so both endpoints are open to
*any* authenticated identity — same rule `GET /facts` uses, not the
Admin-only rule `POST /facts` uses. Neither endpoint is unauthenticated.

Status codes differ between the two endpoints on purpose: `POST
/assessments/quiz` creates exactly one new resource (a Quiz), so 201,
same as `POST /facts`. `POST /assessments/flashcards` creates a *list*
of independent Flashcard resources (Batch-01's confirmed "many
independent aggregates" design), so — same reasoning `POST
/facts/bulk`'s own docstring gives — 200, not 201: there's no single
created resource a `Location` header could point at.

`QuizMustHaveAtLeastOneQuestionError` (raised when a topic has no Facts,
or every Fact fails generation) is mapped in `errors.py`, registered in
`main.py`. `LLMProviderError`/`MalformedLLMResponseError` never reach
this layer — both use cases catch them internally (best-effort,
Assessment Batch-01).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from apps.assessment.composition import build_generate_flashcards, build_generate_quiz
from apps.assessment.use_cases import GenerateFlashcardsRequest, GenerateQuizRequest

from ..dependencies import get_current_identity, get_db_session
from ..schemas.assessment import (
    GenerateFlashcardsResponseSchema,
    GenerateForTopicRequestSchema,
    GenerateQuizResponseSchema,
)

router = APIRouter(prefix="/assessments", tags=["assessments"])


@router.post(
    "/quiz",
    response_model=GenerateQuizResponseSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_identity)],
)
def generate_quiz(
    request: GenerateForTopicRequestSchema,
    session: Session = Depends(get_db_session),
) -> GenerateQuizResponseSchema:
    """Generate a Quiz covering every Fact in a topic. Any authenticated
    identity.

    One question per Fact, uncapped; a Fact that fails generation is
    skipped and reported, not allowed to fail the whole request. Raises
    (422, via `errors.py`) if the topic has no Facts, or every Fact
    fails generation.
    """
    use_case = build_generate_quiz(session)

    result = use_case.execute(
        GenerateQuizRequest(topic=request.topic, max_count=request.max_count)
    )

    return GenerateQuizResponseSchema.from_result(result)


@router.post(
    "/flashcards",
    response_model=GenerateFlashcardsResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_identity)],
)
def generate_flashcards(
    request: GenerateForTopicRequestSchema,
    session: Session = Depends(get_db_session),
) -> GenerateFlashcardsResponseSchema:
    """Generate one Flashcard per Fact in a topic. Any authenticated
    identity.

    Unlike `generate_quiz`, a topic with no Facts (or where every Fact
    fails generation) is not an error — it returns an empty
    `flashcards` list, same as the use case itself.
    """
    use_case = build_generate_flashcards(session)

    result = use_case.execute(
        GenerateFlashcardsRequest(topic=request.topic, max_count=request.max_count)
    )

    return GenerateFlashcardsResponseSchema.from_result(result)
