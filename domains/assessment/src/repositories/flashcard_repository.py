"""Flashcard Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.assessment.src.aggregates.flashcard import Flashcard


@runtime_checkable
class FlashcardRepository(Protocol):
    """Port for persisting Flashcard aggregates.

    Same shape and same "one operation for now" reasoning as
    `QuizRepository` — see that port's own docstring.
    """

    def save(self, flashcard: Flashcard) -> None:
        """Persist a new Flashcard."""
        ...
