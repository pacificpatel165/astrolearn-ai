"""SQLAlchemy-backed MessageRepository adapter."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.conversation.src.aggregates.message import Message
from domains.conversation.src.value_objects.conversation_id import ConversationId
from domains.conversation.src.value_objects.message_id import MessageId
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .message_mapper import to_domain, to_model
from .models.message_model import MessageModel


class SqlAlchemyMessageRepository:
    """Postgres-backed implementation of the Conversation domain's
    MessageRepository port, via SQLAlchemy.

    Same shape and reasoning as `SqlAlchemyFactRepository`. Messages
    are create-and-done, same as Fact/Chunk, unlike Conversation — each
    is inserted, never updated.
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def save(self, message: Message) -> None:
        """Persist a Message — one turn within a Conversation."""
        try:
            model = self._session.get(MessageModel, message.id.value)

            if model is None:
                self._session.add(to_model(message))

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)

    def find_by_conversation_id(self, conversation_id: ConversationId) -> list[Message]:
        """Return every Message belonging to the given Conversation, in
        chronological order (by created_at)."""
        try:
            statement = (
                select(MessageModel)
                .where(MessageModel.conversation_id == conversation_id.value)
                .order_by(MessageModel.created_at.asc())
            )
            models = self._session.execute(statement).scalars().all()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return [to_domain(model) for model in models]

    def find_by_id(self, message_id: MessageId) -> Message | None:
        """Return the Message with the given id, or None if it doesn't
        exist."""
        try:
            model = self._session.get(MessageModel, message_id.value)
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None
