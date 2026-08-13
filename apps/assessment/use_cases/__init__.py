"""
Assessment Application Use Cases.
"""

from .generate_flashcards import (
    GenerateFlashcards,
    GenerateFlashcardsRequest,
    GenerateFlashcardsResult,
    SkippedFlashcardFact,
)
from .generate_quiz import (
    GenerateQuiz,
    GenerateQuizRequest,
    GenerateQuizResult,
    SkippedQuizFact,
)

__all__ = [
    "GenerateFlashcards",
    "GenerateFlashcardsRequest",
    "GenerateFlashcardsResult",
    "SkippedFlashcardFact",
    "GenerateQuiz",
    "GenerateQuizRequest",
    "GenerateQuizResult",
    "SkippedQuizFact",
]
