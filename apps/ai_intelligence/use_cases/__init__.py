"""
AI Intelligence Application Use Cases.
"""

from .generate_flashcard_front import (
    GenerateFlashcardFront,
    GenerateFlashcardFrontRequest,
    GenerateFlashcardFrontResult,
)
from .generate_quiz_question import (
    GenerateQuizQuestion,
    GenerateQuizQuestionRequest,
    GenerateQuizQuestionResult,
)
from .generate_text import GenerateText, GenerateTextRequest, GenerateTextResult
from .index_fact import IndexFact, IndexFactRequest, IndexFactResult

__all__ = [
    "GenerateFlashcardFront",
    "GenerateFlashcardFrontRequest",
    "GenerateFlashcardFrontResult",
    "GenerateQuizQuestion",
    "GenerateQuizQuestionRequest",
    "GenerateQuizQuestionResult",
    "GenerateText",
    "GenerateTextRequest",
    "GenerateTextResult",
    "IndexFact",
    "IndexFactRequest",
    "IndexFactResult",
]
