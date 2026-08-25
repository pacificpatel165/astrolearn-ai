"""Mapping between the Conversation aggregate and its ORM row shape.

Same one-file-knows-both-shapes convention `document_mapper.py`
established: `SqlAlchemyConversationRepository` only orchestrates
(query, translate exceptions, commit), never maps.
"""

from __future__ import annotations

from domains.conversation.src.aggregates.conversation import Conversation
from domains.conversation.src.value_objects import ConversationId

from .models.conversation_model import ConversationModel


def to_model(conversation: Conversation) -> ConversationModel:
    """Build a brand-new ORM row from a Conversation aggregate (for
    inserts)."""
    return ConversationModel(
        id=conversation.id.value,
        learner_id=conversation.learner_id,
        started_at=conversation.started_at,
    )


def to_domain(model: ConversationModel) -> Conversation:
    """Reconstruct a Conversation aggregate from an ORM row.

    Uses `Conversation.__init__` directly, not `Conversation.create()`
    — same reasoning `document_mapper.to_domain` gives, even though
    `Conversation.create()` itself fires no event to accidentally
    re-fire; kept consistent so every mapper in this file follows the
    same rule without a reader needing to check whether it matters for
    this particular aggregate.
    """
    return Conversation(
        id=ConversationId(model.id),
        learner_id=model.learner_id,
        started_at=model.started_at,
    )
