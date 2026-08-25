"""Message Aggregate."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from domains.conversation.src.exceptions import InvalidMessageProvenanceError
from domains.conversation.src.value_objects import (
    AnswerSource,
    ConversationId,
    MessageContent,
    MessageId,
    MessageRole,
)


class Message:
    """Represents the Message aggregate root — one turn (learner
    question or assistant answer) within a Conversation.

    A separate aggregate from Conversation, not an entity embedded on
    it — confirmed design call (ADR-012's own Rationale): a
    conversation's message count is open-ended, the same "list X for Y
    independently" trigger that already led Knowledge to normalize
    Chunk instead of embedding it on Document.

    No domain event fired on `create()` — same reasoning `Chunk`'s own
    docstring gives: Messages are produced one exchange at a time by
    AskQuestion (the deferred orchestration batch), which already holds
    the aggregate directly with no need to react to an event about it.
    """

    __slots__: Final = (
        "_answer_source",
        "_content",
        "_conversation_id",
        "_created_at",
        "_id",
        "_role",
    )

    def __init__(
        self,
        *,
        id: MessageId,
        conversation_id: ConversationId,
        role: MessageRole,
        content: MessageContent,
        answer_source: AnswerSource | None,
        created_at: datetime,
    ) -> None:
        """Initialize an existing Message.

        Plain constructor, not `create()` — same split every other
        aggregate in this codebase keeps.

        Raises:
            InvalidMessageProvenanceError: If `role`/`answer_source`
                violate ADR-012's rule — see that exception's own
                docstring.
        """
        if role is MessageRole.LEARNER and answer_source is not None:
            raise InvalidMessageProvenanceError(
                "A LEARNER message must not carry an answer_source."
            )

        if role is MessageRole.ASSISTANT and answer_source is None:
            raise InvalidMessageProvenanceError(
                "An ASSISTANT message must carry an answer_source."
            )

        self._id = id
        self._conversation_id = conversation_id
        self._role = role
        self._content = content
        self._answer_source = answer_source
        self._created_at = created_at

    @classmethod
    def create(
        cls,
        *,
        conversation_id: ConversationId,
        role: MessageRole,
        content: MessageContent,
        answer_source: AnswerSource | None = None,
    ) -> Message:
        """Create a new Message belonging to the given Conversation."""
        return cls(
            id=MessageId.new(),
            conversation_id=conversation_id,
            role=role,
            content=content,
            answer_source=answer_source,
            created_at=datetime.now(UTC),
        )

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> MessageId:
        """Return the message's identifier."""
        return self._id

    @property
    def conversation_id(self) -> ConversationId:
        """Return the identifier of the Conversation this message
        belongs to."""
        return self._conversation_id

    @property
    def role(self) -> MessageRole:
        """Return who authored this message."""
        return self._role

    @property
    def content(self) -> MessageContent:
        """Return the message's text content."""
        return self._content

    @property
    def answer_source(self) -> AnswerSource | None:
        """Return this message's answer provenance — always `None` for
        a LEARNER message, always set for an ASSISTANT message."""
        return self._answer_source

    @property
    def created_at(self) -> datetime:
        """Return when this message was created."""
        return self._created_at

    # ------------------------------------------------------------------
    # Equality
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        """Compare Messages by identity, not by value — same convention
        every other aggregate in this codebase follows."""
        if not isinstance(other, Message):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on MessageId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"Message(id={self.id!r}, conversation_id={self.conversation_id!r}, "
            f"role={self.role!r})"
        )
