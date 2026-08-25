"""Mapping between the Message aggregate and its ORM row shape.

Same one-file-knows-both-shapes convention `chunk_mapper.py`/
`conversation_mapper.py` established.
"""

from __future__ import annotations

from domains.conversation.src.aggregates.message import Message
from domains.conversation.src.value_objects import (
    AnswerSource,
    ConversationId,
    MessageContent,
    MessageId,
    MessageRole,
)

from .models.message_model import MessageModel


def to_model(message: Message) -> MessageModel:
    """Build a brand-new ORM row from a Message aggregate (for
    inserts)."""
    return MessageModel(
        id=message.id.value,
        conversation_id=message.conversation_id.value,
        role=message.role.value,
        content=message.content.value,
        answer_source=(
            message.answer_source.value if message.answer_source is not None else None
        ),
        created_at=message.created_at,
    )


def to_domain(model: MessageModel) -> Message:
    """Reconstruct a Message aggregate from an ORM row.

    Uses `Message.__init__` directly, not `Message.create()` — same
    reasoning `chunk_mapper.to_domain`/`conversation_mapper.to_domain`
    give.
    """
    return Message(
        id=MessageId(model.id),
        conversation_id=ConversationId(model.conversation_id),
        role=MessageRole(model.role),
        content=MessageContent.from_string(model.content),
        answer_source=(
            AnswerSource(model.answer_source)
            if model.answer_source is not None
            else None
        ),
        created_at=model.created_at,
    )
