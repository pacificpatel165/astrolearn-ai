"""
Conversation Domain Repositories.

This package holds the domain's outbound ports — dependency-inverted
interfaces to capabilities the domain needs but must not implement
itself (ADR-001), same convention `domains/knowledge/src/repositories/`
established.
"""

from .conversation_repository import ConversationRepository
from .message_repository import MessageRepository

__all__ = [
    "ConversationRepository",
    "MessageRepository",
]
