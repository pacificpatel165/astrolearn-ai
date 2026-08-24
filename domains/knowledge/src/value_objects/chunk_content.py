"""
ChunkContent Value Object.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from domains.knowledge.src.exceptions import InvalidChunkContentError


@dataclass(frozen=True, slots=True)
class ChunkContent:
    """Represents the text of a single Chunk — a ~500-token slice of a
    Document's extracted body_text (ADR-013 Decision point 2), produced
    by the real chunking algorithm in Batch 04.

    MAX_LENGTH here is a domain-level safety net, not an attempt to
    enforce the ~500-token target precisely — real tokenization needs a
    real tokenizer, which is Batch 04's concern, not this value object's.
    ~500 tokens of English text is roughly 2000-3000 characters, so a
    3000-character ceiling catches a chunking-algorithm bug (e.g. it
    forgot to split at all) without this domain layer knowing anything
    about tokens.
    """

    MAX_LENGTH: ClassVar[int] = 3000
    value: str

    @classmethod
    def from_string(cls, value: str) -> "ChunkContent":
        """Create a ChunkContent from raw input.

        Raises:
            InvalidChunkContentError:
                If empty (after stripping) or over MAX_LENGTH.
        """
        if not isinstance(value, str):
            raise InvalidChunkContentError("Chunk content must be a string.")

        value = value.strip()

        if not value:
            raise InvalidChunkContentError("Chunk content cannot be empty.")

        if len(value) > cls.MAX_LENGTH:
            raise InvalidChunkContentError(
                f"Chunk content cannot exceed {cls.MAX_LENGTH} characters."
            )

        return cls(value)

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        preview = self.value if len(self.value) <= 50 else f"{self.value[:47]}..."
        return f"ChunkContent(value='{preview}')"
