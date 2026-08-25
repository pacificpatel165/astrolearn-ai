"""
ConversationId Value Object.

Represents the unique business identifier for a Conversation aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.conversation.src.exceptions import InvalidConversationIdError


@dataclass(frozen=True, slots=True)
class ConversationId:
    """Represents the unique business identifier of a Conversation.

    Same shape as every other id value object in this project (FactId,
    DocumentId, ...) — an immutable wrapper around a UUID, giving the
    rest of the domain a type-safe identifier instead of a bare
    UUID/str that could be mixed up with MessageId.

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> ConversationId:
        """Create a new ConversationId."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> ConversationId:
        """Create a ConversationId from a UUID string.

        Raises:
            InvalidConversationIdError: If the supplied string is not a
                valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidConversationIdError(
                f"'{value}' is not a valid ConversationId."
            ) from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"ConversationId('{self.value}')"
