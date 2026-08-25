"""
MessageContent Value Object.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from domains.conversation.src.exceptions import InvalidMessageContentError


@dataclass(frozen=True, slots=True)
class MessageContent:
    """Represents the text of a single Message — either a learner's
    question or the assistant's answer.

    A more generous ceiling than FactContent (500) or ChunkContent
    (3000): an assistant answer can legitimately compose several
    retrieved Chunks' worth of content into one response. 5000
    characters is a domain-level safety net against a runaway/looping
    LLM response, not an attempt to bound a "normal" answer precisely —
    same "real tokenization is a different layer's concern" reasoning
    ChunkContent's own docstring gives for its own ceiling.
    """

    MAX_LENGTH: ClassVar[int] = 5000
    value: str

    @classmethod
    def from_string(cls, value: str) -> MessageContent:
        """Create a MessageContent from raw input.

        Raises:
            InvalidMessageContentError:
                If empty (after stripping) or over MAX_LENGTH.
        """
        if not isinstance(value, str):
            raise InvalidMessageContentError("Message content must be a string.")

        value = value.strip()

        if not value:
            raise InvalidMessageContentError("Message content cannot be empty.")

        if len(value) > cls.MAX_LENGTH:
            raise InvalidMessageContentError(
                f"Message content cannot exceed {cls.MAX_LENGTH} characters."
            )

        return cls(value)

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        preview = self.value if len(self.value) <= 50 else f"{self.value[:47]}..."
        return f"MessageContent(value='{preview}')"
