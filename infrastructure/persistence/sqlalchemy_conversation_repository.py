"""SQLAlchemy-backed ConversationRepository adapter."""

from __future__ import annotations

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.conversation.src.aggregates.conversation import Conversation
from domains.conversation.src.value_objects.conversation_id import ConversationId
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .conversation_mapper import to_domain, to_model
from .models.conversation_model import ConversationModel


class SqlAlchemyConversationRepository:
    """Postgres-backed implementation of the Conversation domain's
    ConversationRepository port, via SQLAlchemy.

    Same shape and reasoning as `SqlAlchemyFactRepository`: satisfies
    `domains.conversation.src.repositories.ConversationRepository`
    structurally (Protocol matching), never imports or references that
    Protocol, and takes a `Session` through the constructor rather than
    opening one itself. `save` is insert-only in practice — nothing in
    `Conversation` mutates it after creation in this batch — same
    look-up-by-primary-key-first discipline `SqlAlchemyFactRepository`
    already follows for the same reason.
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def save(self, conversation: Conversation) -> None:
        """Persist a Conversation — a new chat session."""
        try:
            model = self._session.get(ConversationModel, conversation.id.value)

            if model is None:
                self._session.add(to_model(conversation))

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)

    def find_by_id(self, conversation_id: ConversationId) -> Conversation | None:
        """Return the Conversation with the given id, or None if it
        doesn't exist."""
        try:
            model = self._session.get(ConversationModel, conversation_id.value)
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None
