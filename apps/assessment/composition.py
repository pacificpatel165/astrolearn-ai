"""Composition Root for apps/assessment — wires real adapters together.

Deliberately not built in Batch-01, for the exact reason
`apps/knowledge/composition.py`'s own docstring gives: nothing real to
bind yet — only `InMemoryQuizRepository`/`InMemoryFlashcardRepository`,
test fakes. Now that `SqlAlchemyQuizRepository`/`SqlAlchemyFlashcardRepository`
(Batch-02) exist, this is the one file allowed to import concrete
infrastructure classes on behalf of Assessment's application layer.
`GenerateQuiz`/`GenerateFlashcards` themselves only ever depend on
`QuizRepository`/`FlashcardRepository`, never on `infrastructure/`
directly.

The one thing that makes this composition root different from
`apps/knowledge`'s or `apps/ai_intelligence`'s own: it wires together
*two other domains'* composition roots at once —
`apps.knowledge.composition.build_list_facts_by_topic(session)` and
`apps.ai_intelligence.composition.build_generate_quiz_question()`/
`build_generate_flashcard_front()` — alongside this domain's own real
repository. Same "the one place allowed to talk to both domains"
reasoning `apps/assessment/__init__.py` already documents for the use
cases themselves, extended to composition.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from apps.ai_intelligence.composition import (
    build_generate_flashcard_front,
    build_generate_quiz_question,
)
from apps.knowledge.composition import build_list_facts_by_topic
from infrastructure.persistence import (
    SqlAlchemyCachedFlashcardFrontRepository,
    SqlAlchemyCachedQuizQuestionRepository,
    SqlAlchemyFlashcardRepository,
    SqlAlchemyQuizRepository,
)

from .use_cases import GenerateFlashcards, GenerateQuiz


def build_generate_quiz(session: Session) -> GenerateQuiz:
    """Wire a fully real GenerateQuiz use case for one unit of work.

    A `Session` is passed in rather than created here — same
    one-Session-per-call contract every `build_*` function taking a
    session in this codebase follows. Only the Knowledge lookup and
    this domain's own repositories need that session; the AI
    Intelligence call has no database unit-of-work to participate in
    (see that domain's own `composition.py` docstring).

    Batch-05: also wires `SqlAlchemyCachedQuizQuestionRepository`,
    sharing the same `Session` as `SqlAlchemyQuizRepository` — a
    cache-write and the Quiz save it accompanies commit as part of the
    same request, same as every other repository pairing in this
    composition root.
    """
    return GenerateQuiz(
        list_facts_by_topic=build_list_facts_by_topic(session),
        generate_quiz_question=build_generate_quiz_question(),
        repository=SqlAlchemyQuizRepository(session),
        cached_quiz_question_repository=SqlAlchemyCachedQuizQuestionRepository(session),
    )


def build_generate_flashcards(session: Session) -> GenerateFlashcards:
    """Wire a fully real GenerateFlashcards use case for one unit of work.

    Batch-05: also wires `SqlAlchemyCachedFlashcardFrontRepository` —
    same reasoning as `build_generate_quiz`'s own Batch-05 note.
    """
    return GenerateFlashcards(
        list_facts_by_topic=build_list_facts_by_topic(session),
        generate_flashcard_front=build_generate_flashcard_front(),
        repository=SqlAlchemyFlashcardRepository(session),
        cached_flashcard_front_repository=SqlAlchemyCachedFlashcardFrontRepository(
            session
        ),
    )
