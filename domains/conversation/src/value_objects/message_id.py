"""
MessageId Value Object.

Represents the unique business identifier for a Message aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from domains.conversation.src.exceptions import InvalidMessageIdError


@dataclass(frozen=True, slots=True)
class MessageId:
    """Represents the unique business identifier of a Message.

    Same shape as ConversationId — an immutable wrapper around a UUID.

    Attributes:
        value: The underlying UUID value.
    """

    value: UUID

    @classmethod
    def new(cls) -> MessageId:
        """Create a new MessageId."""
        return cls(uuid4())

    @classmethod
    def from_string(cls, value: str) -> MessageId:
        """Create a MessageId from a UUID string.

        Raises:
            InvalidMessageIdError: If the supplied string is not a
                valid UUID.
        """
        try:
            return cls(UUID(value))
        except (ValueError, TypeError) as exc:
            raise InvalidMessageIdError(f"'{value}' is not a valid MessageId.") from exc

    def __str__(self) -> str:
        """Return the UUID as a string."""
        return str(self.value)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"MessageId('{self.value}')"
