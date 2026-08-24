"""
DocumentId Value Object.

Represents the unique business identifier for a Document aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.knowledge.src.exceptions import InvalidDocumentIdError


@dataclass(frozen=True, slots=True)
class DocumentId:
    """Represents the unique business identifier of a Document.

    Same shape as FactId — an immutable wrapper around a UUID, giving the
    rest of the domain a type-safe identifier instead of a bare
    UUID/str that could be mixed up with any other id (in particular,
    ChunkId — the two are easy to confuse since a Chunk always carries
    a document_id alongside its own id).

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> "DocumentId":
        """Create a new DocumentId."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> "DocumentId":
        """Create a DocumentId from a UUID string.

        Raises:
            InvalidDocumentIdError: If the supplied string is not a valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidDocumentIdError(
                f"'{value}' is not a valid DocumentId."
            ) from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"DocumentId('{self.value}')"
