"""SQLAlchemy-backed DocumentRepository adapter."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.knowledge.src.aggregates.document import Document
from domains.knowledge.src.value_objects.document_id import DocumentId
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .document_mapper import to_domain, to_model, update_model
from .models.document_model import DocumentModel


class SqlAlchemyDocumentRepository:
    """Postgres-backed implementation of the Knowledge domain's
    DocumentRepository port, via SQLAlchemy.

    Same shape and reasoning as `SqlAlchemyFactRepository`: satisfies
    `domains.knowledge.src.repositories.DocumentRepository` structurally
    (Protocol matching), never imports or references that Protocol, and
    takes a `Session` through the constructor rather than opening one
    itself.

    Unlike Fact (create-and-done — `save` only ever inserts in
    practice), `Document.save` genuinely handles both cases: a new
    upload (insert) and a status transition on an existing row
    (update via `document_mapper.update_model`) — `Document`'s own
    state machine (Batch-01) means this repository's `save` is called
    repeatedly across a Document's lifecycle, not once.
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def save(self, document: Document) -> None:
        """Persist a Document — a new upload, or a status transition on
        an existing one."""
        try:
            model = self._session.get(DocumentModel, document.id.value)

            if model is None:
                self._session.add(to_model(document))
            else:
                update_model(model, document)

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)

    def find_by_id(self, document_id: DocumentId) -> Document | None:
        """Return the Document with the given id, or None if it doesn't
        exist."""
        try:
            model = self._session.get(DocumentModel, document_id.value)
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None

    def find_all(self) -> list[Document]:
        """Return every Document, oldest `created_at` first — same
        ordering convention `SqlAlchemyFactRepository.find_all` uses.
        Batch 10, the Admin document-list screen's own trigger.
        """
        try:
            statement = select(DocumentModel).order_by(DocumentModel.created_at.asc())
            models = self._session.execute(statement).scalars().all()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return [to_domain(model) for model in models]

    def delete(self, document_id: DocumentId) -> None:
        """Permanently remove the Document row with the given id, if
        present. A no-op if it doesn't exist — same stance
        `SqlAlchemyIdentityRepository.delete` already takes.
        """
        try:
            model = self._session.get(DocumentModel, document_id.value)

            if model is not None:
                self._session.delete(model)
                self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)
