"""In-memory fake implementing FlashcardRepository, for tests only.

Same purpose and same "test-only `find_all` beyond the port's own
`save`" shape as `InMemoryQuizRepository` — see that fake's own
docstring.
"""

from __future__ import annotations

from domains.assessment.src.aggregates.flashcard import Flashcard
from domains.assessment.src.value_objects.flashcard_id import FlashcardId


class InMemoryFlashcardRepository:
    """Dictionary-backed stand-in for the FlashcardRepository port."""

    def __init__(self) -> None:
        self._flashcards: dict[FlashcardId, Flashcard] = {}

    def save(self, flashcard: Flashcard) -> None:
        """Persist a new Flashcard."""
        self._flashcards[flashcard.id] = flashcard

    def find_all(self) -> list[Flashcard]:
        """Return every saved Flashcard — test-only helper, see
        `InMemoryQuizRepository.find_all`'s own docstring.
        """
        return list(self._flashcards.values())
