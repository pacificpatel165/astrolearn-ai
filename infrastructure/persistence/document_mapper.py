"""Mapping between the Document aggregate and its ORM row shape.

Same one-file-knows-both-shapes convention `fact_mapper.py` established:
`SqlAlchemyDocumentRepository` only orchestrates (query, translate
exceptions, commit), never maps.
"""

from __future__ import annotations

from domains.knowledge.src.aggregates.document import Document
from domains.knowledge.src.value_objects import (
    DocumentFormat,
    DocumentId,
    DocumentStatus,
)

from .models.document_model import DocumentModel


def to_model(document: Document) -> DocumentModel:
    """Build a brand-new ORM row from a Document aggregate (for inserts)."""
    return DocumentModel(
        id=document.id.value,
        source_format=document.source_format.value,
        object_key=document.object_key,
        status=document.status.value,
        title=document.title,
        original_filename=document.original_filename,
        published_at=document.published_at,
        error_message=document.error_message,
        created_at=document.created_at,
    )


def update_model(model: DocumentModel, document: Document) -> None:
    """Copy a Document aggregate's current state onto an existing ORM row
    (for updates — a status transition, most commonly).

    Only the fields a status transition can actually change; `id`,
    `source_format`, `object_key`, `original_filename`, and `created_at`
    never change after creation, same "id/created_at are set once"
    assumption `fact_mapper.py` already makes for Fact.
    """
    model.status = document.status.value
    model.title = document.title
    model.published_at = document.published_at
    model.error_message = document.error_message


def to_domain(model: DocumentModel) -> Document:
    """Reconstruct a Document aggregate from an ORM row.

    Uses `Document.__init__` directly, not `Document.create()` —
    reconstructing a Document that already exists must never re-fire
    `DocumentUploaded`, same reasoning `Document.__init__`'s own
    docstring gives.
    """
    return Document(
        id=DocumentId(model.id),
        source_format=DocumentFormat(model.source_format),
        object_key=model.object_key,
        status=DocumentStatus(model.status),
        title=model.title,
        original_filename=model.original_filename,
        published_at=model.published_at,
        error_message=model.error_message,
        created_at=model.created_at,
    )
