"""SQLAlchemy-backed ChunkRepository adapter."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.knowledge.src.aggregates.chunk import Chunk
from domains.knowledge.src.value_objects.chunk_id import ChunkId
from domains.knowledge.src.value_objects.document_id import DocumentId
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .chunk_mapper import to_domain, to_model
from .models.chunk_model import ChunkModel


class SqlAlchemyChunkRepository:
    """Postgres-backed implementation of the Knowledge domain's
    ChunkRepository port, via SQLAlchemy.

    Same shape and reasoning as `SqlAlchemyFactRepository`. `save_many`
    mirrors the port's own real call shape (Batch-04's processing step
    always produces a whole Document's worth of Chunks in one pass) —
    each is inserted, never updated; Chunks are create-and-done, same as
    Fact, unlike Document.
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def save_many(self, chunks: list[Chunk]) -> None:
        """Persist a batch of Chunks, typically a whole Document's worth
        produced by one chunking pass."""
        try:
            for chunk in chunks:
                model = self._session.get(ChunkModel, chunk.id.value)

                if model is None:
                    self._session.add(to_model(chunk))

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)

    def find_by_document_id(self, document_id: DocumentId) -> list[Chunk]:
        """Return every Chunk belonging to the given Document, in
        reading order (by sequence_number)."""
        try:
            statement = (
                select(ChunkModel)
                .where(ChunkModel.document_id == document_id.value)
                .order_by(ChunkModel.sequence_number.asc())
            )
            models = self._session.execute(statement).scalars().all()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return [to_domain(model) for model in models]

    def find_by_id(self, chunk_id: ChunkId) -> Chunk | None:
        """Return the Chunk with the given id, or None if it doesn't
        exist."""
        try:
            model = self._session.get(ChunkModel, chunk_id.value)
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None

    def delete_by_document_id(self, document_id: DocumentId) -> None:
        """Delete every Chunk belonging to the given Document — one bulk
        `DELETE ... WHERE`, not a loop of single-row deletes, matching
        `save_many`'s own "whole Document's worth at once" call shape.
        """
        try:
            statement = delete(ChunkModel).where(
                ChunkModel.document_id == document_id.value
            )
            self._session.execute(statement)
            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)
