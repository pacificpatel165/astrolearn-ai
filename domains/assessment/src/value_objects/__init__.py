"""
Assessment Domain Value Objects.

Only identifiers so far — deliberately not a `QuestionText`/`AnswerText`
value object wrapping the question/answer/distractor strings the way
Knowledge wraps its own content in `FactContent`/`Topic`. Those strings
already pass through validation once, at the point they're produced
(`Topic.from_string`/`FactContent.from_string` in Knowledge, the
"?"-ending check in AI Intelligence's `GenerateQuizQuestion`/
`GenerateFlashcardFront`) before Assessment ever sees them — a second
value-object re-validating the same text a step later would just
duplicate that check, not add a new guarantee. Add one here the day a
real rule specific to Assessment (e.g. a max question length different
from Knowledge's) actually needs enforcing.
"""

from .cached_flashcard_front_id import CachedFlashcardFrontId
from .cached_quiz_question_id import CachedQuizQuestionId
from .flashcard_id import FlashcardId
from .quiz_id import QuizId
from .quiz_question_id import QuizQuestionId

__all__ = [
    "CachedFlashcardFrontId",
    "CachedQuizQuestionId",
    "FlashcardId",
    "QuizId",
    "QuizQuestionId",
]
