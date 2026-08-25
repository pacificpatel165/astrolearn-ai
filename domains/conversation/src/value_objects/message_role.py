"""
MessageRole Value Object.

Represents who authored a Message.
"""

from __future__ import annotations

from enum import StrEnum


class MessageRole(StrEnum):
    """Represents whether a Message was authored by the learner or the
    assistant, per ADR-012's `Message` shape.

    Same `StrEnum` shape as Knowledge's `DocumentStatus` — a closed set
    of values, no behavior on this value object itself (the invariant
    coupling `role` to `answer_source` lives on `Message.create()`, not
    here, same split `DocumentStatus`/`Document.mark_ready()` already
    establish).

    Attributes:
        LEARNER: The learner asked this Message's content as a question.
        ASSISTANT: The assistant answered with this Message's content.
    """

    LEARNER = "LEARNER"
    ASSISTANT = "ASSISTANT"

    def __str__(self) -> str:
        """Return the role as a string."""
        return self.value
