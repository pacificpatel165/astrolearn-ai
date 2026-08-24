"""
ChunkId Value Object.

Represents the unique business identifier for a Chunk aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.knowledge.src.exceptions import InvalidChunkIdError


@dataclass(frozen=True, slots=True)
class ChunkId:
    """Represents the unique business identifier of a Chunk.

    Same shape as FactId/DocumentId — an immutable wrapper around a UUID.

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> "ChunkId":
        """Create a new ChunkId."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "ChunkId":
        """Create a ChunkId from a UUID string.

        Raises:
            InvalidChunkIdError: If the supplied string is not a valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidChunkIdError(f"'{value}' is not a valid ChunkId.") from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"ChunkId('{self.value}')"
